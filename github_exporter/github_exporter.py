#!/usr/bin/env python3
"""
GitHub Metrics Exporter for Prometheus
Comprehensive GitHub repository metrics collection with multi-target support
Supports monitoring multiple repositories, organizations, and users
"""

import os
import time
import logging
import requests
from datetime import datetime, timedelta
from prometheus_client import start_http_server, Gauge, Counter, Histogram, Info
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import concurrent.futures
from threading import Lock

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class GitHubExporter:
    def __init__(self):
        self.github_token = os.getenv('GITHUB_TOKEN')
        self.copilot_token = os.getenv('GITHUB_COPILOT_TOKEN')
        
        # Multi-target support
        self.github_repos = self._parse_list(os.getenv('GITHUB_REPOS', ''))
        self.copilot_units = self._parse_list(os.getenv('GITHUB_COPILOT_UNITS', ''))
        
        self.scrape_interval = int(os.getenv('SCRAPE_INTERVAL', '300'))
        self.port = int(os.getenv('EXPORTER_PORT', '9171'))
        self.concurrency = int(os.getenv('FETCH_CONCURRENCY', '5'))
        
        # Determine which tokens to use based on availability
        if not self.github_token and not self.copilot_token:
            raise ValueError("At least one of GITHUB_TOKEN or GITHUB_COPILOT_TOKEN must be set")
        
        if not self.github_repos:
            raise ValueError("GITHUB_REPOS must be set")
        
        if not self.copilot_units and self.copilot_token:
            raise ValueError("GITHUB_COPILOT_UNITS must be set when GITHUB_COPILOT_TOKEN is provided")
        
        # Initialize sessions based on token availability
        self.session = None
        
        # GITHUB_COPILOT_TOKEN set  
        if self.copilot_token:
            self.session = self._create_session(self.copilot_token)
            logger.info("Using GITHUB_COPILOT_TOKEN for both regular and Copilot metrics")

        # GITHUB_TOKEN set
        elif self.github_token:
            self.session = self._create_session(self.github_token)
            logger.info("Using GITHUB_TOKEN for regular metrics only")
                    
        else:
            raise ValueError("At least one of GITHUB_TOKEN or GITHUB_COPILOT_TOKEN must be set")
        
        self.metrics_lock = Lock()
        
        # Initialize metrics
        self._init_github_metrics()
        if self.copilot_token:
            self._init_copilot_metrics()
        
    def _parse_list(self, value):
        """Parse comma-separated list from environment variable"""
        if not value:
            return []
        return [item.strip() for item in value.split(',') if item.strip()]
        
    def _create_session(self, token):
        """Create a requests session with retry strategy"""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        session.headers.update({
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        })
        return session

    def _init_github_metrics(self):
        """Initialize Prometheus metrics"""
        # Repository Info
        self.repo_info = Info('github_repo_info', 'Repository information', 
                             ['owner', 'repo', 'language', 'license'])
        
        # Basic repository metrics (compatible with basic exporter)
        self.stars = Gauge('github_repo_stars', 'Number of stars', ['owner', 'repo', 'private', 'fork', 'archived', 'license', 'language'])
        self.forks = Gauge('github_repo_forks', 'Number of forks', ['owner', 'repo', 'private', 'fork', 'archived', 'license', 'language'])
        self.watchers = Gauge('github_repo_watchers', 'Number of watchers', ['owner', 'repo', 'private', 'fork', 'archived', 'license', 'language'])
        self.open_issues = Gauge('github_repo_open_issues', 'Number of open issues', ['owner', 'repo', 'private', 'fork', 'archived', 'license', 'language'])
        self.size = Gauge('github_repo_size_kb', 'Repository size in KB', ['owner', 'repo', 'private', 'fork', 'archived', 'license', 'language'])
        
        # Enhanced metrics
        self.prs_open = Gauge('github_pull_requests_open_total', 'Open pull requests', ['owner', 'repo'])
        self.prs_merged = Counter('github_pull_requests_merged_total', 'Merged pull requests', ['owner', 'repo', 'author'])
        self.prs_closed = Counter('github_pull_requests_closed_total', 'Closed pull requests', ['owner', 'repo', 'author'])
        self.pr_merge_time = Histogram('github_pull_request_merge_time_hours', 'Time to merge PR in hours', 
                                      ['owner', 'repo'], buckets=[1, 6, 12, 24, 48, 168, float('inf')])
        
        # NEW: Productivity metrics
        self.pr_cycle_time = Histogram('github_pr_cycle_time_hours', 'Full PR cycle time (creation to merge)', 
                                      ['owner', 'repo'], buckets=[1, 6, 12, 24, 48, 168, float('inf')])
        self.pr_review_response_time = Histogram('github_pr_review_response_time_hours', 'Time to first review', 
                                               ['owner', 'repo'], buckets=[0.5, 2, 8, 24, 72, 168, float('inf')])
        self.pr_review_comments = Gauge('github_pr_review_comments_total', 'Review comments per PR', 
                                       ['owner', 'repo', 'pr_number', 'author'])
        self.pr_review_comment_density = Gauge('github_pr_review_comment_density', 'Avg review comments per PR', 
                                              ['owner', 'repo'])
        self.deployment_frequency = Counter('github_deployment_frequency_total', 'Deployment/release frequency', 
                                          ['owner', 'repo', 'environment'])
        self.weekly_throughput_per_dev = Gauge('github_weekly_throughput_per_developer', 'PRs merged per developer per week', 
                                              ['owner', 'repo', 'author'])
        
        # Enhanced code metrics
        self.total_lines_added = Counter('github_lines_added_total', 'Total lines of code added', ['owner', 'repo', 'author'])
        self.total_lines_deleted = Counter('github_lines_deleted_total', 'Total lines of code deleted', ['owner', 'repo', 'author'])
        self.total_commits_all_time = Counter('github_commits_all_time_total', 'All-time commit count', ['owner', 'repo', 'author'])
        
        # Issue metrics
        self.issues_opened = Counter('github_issues_opened_total', 'Issues opened', ['owner', 'repo', 'author'])
        self.issues_closed = Counter('github_issues_closed_total', 'Issues closed', ['owner', 'repo', 'author'])
        self.issue_close_time = Histogram('github_issue_close_time_hours', 'Time to close issue in hours',
                                         ['owner', 'repo'], buckets=[1, 6, 12, 24, 48, 168, float('inf')])
        
        # Commit metrics
        self.commits = Counter('github_commits_total', 'Total commits', ['owner', 'repo', 'author'])
        self.commits_last_week = Gauge('github_commits_last_week_total', 'Commits in last week', ['owner', 'repo'])
        
        # Release metrics
        self.releases = Gauge('github_releases_total', 'Total releases', ['owner', 'repo'])
        self.latest_release_age_days = Gauge('github_latest_release_age_days', 'Days since latest release', ['owner', 'repo'])
        self.release_downloads = Gauge('github_repo_release_downloads', 'Release download count', 
                                      ['owner', 'repo', 'release', 'asset', 'tag', 'created_at'])
        
        # Contributor metrics
        self.contributors = Gauge('github_contributors_total', 'Total contributors', ['owner', 'repo'])
        self.contributor_commits = Gauge('github_contributor_commits_total', 'Commits per contributor', 
                                        ['owner', 'repo', 'contributor'])
        
        # Code frequency metrics
        self.additions_last_week = Gauge('github_additions_last_week_total', 'Lines added last week', ['owner', 'repo'])
        self.deletions_last_week = Gauge('github_deletions_last_week_total', 'Lines deleted last week', ['owner', 'repo'])
        
        # API rate limit metrics
        self.rate_limit_remaining = Gauge('github_rate_remaining', 'Remaining API calls', ['resource'])
        self.rate_limit_limit = Gauge('github_rate_limit', 'API rate limit', ['resource'])
        self.rate_limit_reset = Gauge('github_rate_reset', 'Rate limit reset timestamp', ['resource'])
        
        # Scrape metrics
        self.scrape_duration = Histogram('github_scrape_duration_seconds', 'Time spent scraping GitHub API')
        self.scrape_errors = Counter('github_scrape_errors_total', 'Number of scrape errors')

    def _init_copilot_metrics(self):
        # GitHub Copilot Metrics
        self.copilot_active_users = Gauge('github_copilot_active_users_total', 'Total active Copilot users', ['org', 'date'])
        self.copilot_engaged_users = Gauge('github_copilot_engaged_users_total', 'Total engaged Copilot users', ['org', 'date'])
        
        # Copilot IDE Code Completions
        self.copilot_completions_engaged_users = Gauge('github_copilot_completions_engaged_users', 'Users engaged with code completions', ['org', 'date'])
        self.copilot_completions_by_language = Gauge('github_copilot_completions_by_language_engaged_users', 'Users engaged by language', ['org', 'date', 'language'])
        self.copilot_completions_by_editor = Gauge('github_copilot_completions_by_editor_engaged_users', 'Users engaged by editor', ['org', 'date', 'editor'])
        self.copilot_completions_by_model = Gauge('github_copilot_completions_by_model_engaged_users', 'Users engaged by model', ['org', 'date', 'model'])
        self.copilot_code_suggestions = Gauge('github_copilot_code_suggestions_total', 'Total code suggestions', ['org', 'date', 'language', 'editor', 'model'])
        self.copilot_code_acceptances = Gauge('github_copilot_code_acceptances_total', 'Total code acceptances', ['org', 'date', 'language', 'editor', 'model'])
        self.copilot_lines_suggested = Gauge('github_copilot_lines_suggested_total', 'Total lines suggested', ['org', 'date', 'language', 'editor', 'model'])
        self.copilot_lines_accepted = Gauge('github_copilot_lines_accepted_total', 'Total lines accepted', ['org', 'date', 'language', 'editor', 'model'])
        
        # Copilot IDE Chat
        self.copilot_chat_engaged_users = Gauge('github_copilot_chat_engaged_users', 'Users engaged with IDE chat', ['org', 'date'])
        self.copilot_chat_by_editor = Gauge('github_copilot_chat_by_editor_engaged_users', 'IDE chat users by editor', ['org', 'date', 'editor'])
        self.copilot_chat_by_model = Gauge('github_copilot_chat_by_model_engaged_users', 'IDE chat users by model', ['org', 'date', 'editor', 'model'])
        self.copilot_total_chats = Gauge('github_copilot_total_chats', 'Total IDE chat sessions', ['org', 'date', 'editor', 'model'])
        self.copilot_chat_insertion_events = Gauge('github_copilot_chat_insertion_events', 'Chat insertion events', ['org', 'date', 'editor', 'model'])
        self.copilot_chat_copy_events = Gauge('github_copilot_chat_copy_events', 'Chat copy events', ['org', 'date', 'editor', 'model'])
        
        # Copilot .com Chat
        self.copilot_dotcom_chat_engaged_users = Gauge('github_copilot_dotcom_chat_engaged_users', 'Users engaged with .com chat', ['org', 'date'])
        self.copilot_dotcom_chat_by_model = Gauge('github_copilot_dotcom_chat_by_model_engaged_users', '.com chat users by model', ['org', 'date', 'model'])
        self.copilot_dotcom_total_chats = Gauge('github_copilot_dotcom_total_chats', 'Total .com chat sessions', ['org', 'date', 'model'])
        
        # Copilot .com Pull Requests
        self.copilot_dotcom_pr_engaged_users = Gauge('github_copilot_dotcom_pr_engaged_users', 'Users engaged with PR summaries', ['org', 'date'])
        self.copilot_dotcom_pr_by_repo = Gauge('github_copilot_dotcom_pr_by_repo_engaged_users', 'PR summary users by repo', ['org', 'date', 'repo'])
        self.copilot_dotcom_pr_by_model = Gauge('github_copilot_dotcom_pr_by_model_engaged_users', 'PR summary users by model', ['org', 'date', 'repo', 'model'])
        self.copilot_pr_summaries_created = Gauge('github_copilot_pr_summaries_created', 'Total PR summaries created', ['org', 'date', 'repo', 'model'])
        
        # Copilot Productivity Insights
        self.copilot_acceptance_rate = Gauge('github_copilot_acceptance_rate', 'Code suggestion acceptance rate', ['org', 'date', 'language', 'editor'])
        self.copilot_productivity_gain = Gauge('github_copilot_productivity_gain_ratio', 'Lines accepted vs suggested ratio', ['org', 'date', 'language', 'editor'])
    
    def _api_request(self, url, params=None):
        """Make API request with error handling"""
        try:
            response = self.session.get(url, params=params, timeout=30)
            
            # Update rate limit metrics
            self._update_rate_limit_metrics(response.headers)
            
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed for {url}: {e}")
            self.scrape_errors.inc()
            return None
    
    def _update_rate_limit_metrics(self, headers):
        """Update rate limit metrics from response headers"""
        with self.metrics_lock:
            if 'X-RateLimit-Remaining' in headers:
                self.rate_limit_remaining.labels(resource='core').set(int(headers['X-RateLimit-Remaining']))
            if 'X-RateLimit-Limit' in headers:
                self.rate_limit_limit.labels(resource='core').set(int(headers['X-RateLimit-Limit']))
            if 'X-RateLimit-Reset' in headers:
                self.rate_limit_reset.labels(resource='core').set(int(headers['X-RateLimit-Reset']))
    
    def _get_all_pages(self, url, params=None):
        """Get all pages of paginated API results"""
        results = []
        page = 1
        
        while True:
            page_params = (params or {}).copy()
            page_params['page'] = page
            page_params['per_page'] = 100
            
            data = self._api_request(url, page_params)
            if not data:
                break
                
            if not isinstance(data, list):
                return data
                
            results.extend(data)
            
            if len(data) < 100:  # Last page
                break
            page += 1
            
        return results
    
    def collect_repo_metrics(self, repo_full_name):
        """Collect metrics for a single repository"""
        try:
            owner, repo_name = repo_full_name.split('/', 1)
            base_url = f"https://api.github.com/repos/{owner}/{repo_name}"
            
            # Get repository info
            repo_data = self._api_request(base_url)
            if not repo_data:
                return
            
            # Extract common labels
            labels = {
                'owner': owner,
                'repo': repo_name,
                'private': str(repo_data.get('private', False)).lower(),
                'fork': str(repo_data.get('fork', False)).lower(),
                'archived': str(repo_data.get('archived', False)).lower(),
                'license': repo_data.get('license', {}).get('key', 'unknown') if repo_data.get('license') else 'none',
                'language': repo_data.get('language', 'unknown') or 'unknown'
            }
            
            # Set basic metrics (compatible with basic exporter)
            with self.metrics_lock:
                self.stars.labels(**labels).set(repo_data.get('stargazers_count', 0))
                self.forks.labels(**labels).set(repo_data.get('forks_count', 0))
                self.watchers.labels(**labels).set(repo_data.get('subscribers_count', 0))
                self.open_issues.labels(**labels).set(repo_data.get('open_issues_count', 0))
                self.size.labels(**labels).set(repo_data.get('size', 0))
            
            # Enhanced metrics collection
            self._collect_enhanced_metrics(owner, repo_name, base_url)
            
            logger.info(f"Collected metrics for {repo_full_name}")
            
        except Exception as e:
            logger.error(f"Error collecting metrics for {repo_full_name}: {e}")
            self.scrape_errors.inc()
    
    def _collect_enhanced_metrics(self, owner, repo_name, base_url):
        """Collect enhanced metrics for a repository"""
        # Pull requests
        open_prs = self._get_all_pages(f"{base_url}/pulls", {"state": "open"})
        if open_prs:
            with self.metrics_lock:
                self.prs_open.labels(owner=owner, repo=repo_name).set(len(open_prs))
        
        # Recent closed/merged PRs for productivity analysis
        since = (datetime.now() - timedelta(days=30)).isoformat()
        closed_prs = self._get_all_pages(f"{base_url}/pulls", {"state": "closed", "since": since})
        
        # Track review comment density
        total_review_comments = 0
        total_prs_with_reviews = 0
        
        if closed_prs:
            for pr in closed_prs:
                author = pr.get('user', {}).get('login', 'unknown')
                pr_number = pr.get('number')
                
                with self.metrics_lock:
                    if pr.get('merged_at'):
                        self.prs_merged.labels(owner=owner, repo=repo_name, author=author).inc()
                        
                        # Calculate cycle time (creation to merge)
                        created = datetime.fromisoformat(pr['created_at'].replace('Z', '+00:00'))
                        merged = datetime.fromisoformat(pr['merged_at'].replace('Z', '+00:00'))
                        cycle_time_hours = (merged - created).total_seconds() / 3600
                        self.pr_cycle_time.labels(owner=owner, repo=repo_name).observe(cycle_time_hours)
                        self.pr_merge_time.labels(owner=owner, repo=repo_name).observe(cycle_time_hours)
                        
                        # Track weekly throughput per developer
                        self.weekly_throughput_per_dev.labels(owner=owner, repo=repo_name, author=author).inc()
                    else:
                        self.prs_closed.labels(owner=owner, repo=repo_name, author=author).inc()
                
                # Collect review metrics for this PR
                self._collect_pr_review_metrics(owner, repo_name, pr_number, base_url)
                
                # Count review comments for density calculation
                reviews = self._api_request(f"{base_url}/pulls/{pr_number}/reviews")
                if reviews:
                    review_comment_count = len(reviews)
                    total_review_comments += review_comment_count
                    total_prs_with_reviews += 1
                    
                    with self.metrics_lock:
                        self.pr_review_comments.labels(
                            owner=owner, repo=repo_name, 
                            pr_number=str(pr_number), author=author
                        ).set(review_comment_count)
                        
                        # Calculate review response time (time to first review)
                        if reviews:
                            first_review = min(reviews, key=lambda r: r['submitted_at'])
                            created = datetime.fromisoformat(pr['created_at'].replace('Z', '+00:00'))
                            first_review_time = datetime.fromisoformat(first_review['submitted_at'].replace('Z', '+00:00'))
                            response_time_hours = (first_review_time - created).total_seconds() / 3600
                            self.pr_review_response_time.labels(owner=owner, repo=repo_name).observe(response_time_hours)
        
        # Calculate average review comment density
        if total_prs_with_reviews > 0:
            avg_density = total_review_comments / total_prs_with_reviews
            with self.metrics_lock:
                self.pr_review_comment_density.labels(owner=owner, repo=repo_name).set(avg_density)
        
        # Collect deployment frequency from releases
        self._collect_deployment_metrics(owner, repo_name, base_url)
        
        # Additional enhanced metrics...
        self._collect_commits_metrics(owner, repo_name, base_url)
        self._collect_releases_metrics(owner, repo_name, base_url)
        self._collect_contributors_metrics(owner, repo_name, base_url)
    
    def _collect_pr_review_metrics(self, owner, repo_name, pr_number, base_url):
        """Collect detailed review metrics for a specific PR"""
        try:
            # Get review comments for this PR
            review_comments = self._api_request(f"{base_url}/pulls/{pr_number}/comments")
            if review_comments:
                comment_count = len(review_comments)
                # This is already handled in the main loop, but keeping for completeness
        except Exception as e:
            logger.debug(f"Error collecting review metrics for PR {pr_number}: {e}")
    
    def _collect_deployment_metrics(self, owner, repo_name, base_url):
        """Collect deployment frequency metrics from releases"""
        try:
            # Use releases as proxy for deployment frequency
            since = (datetime.now() - timedelta(days=90)).isoformat()
            releases = self._api_request(f"{base_url}/releases")
            
            if releases:
                recent_releases = [
                    r for r in releases 
                    if datetime.fromisoformat(r['published_at'].replace('Z', '+00:00')) > 
                       datetime.now().replace(tzinfo=datetime.now().astimezone().tzinfo) - timedelta(days=90)
                ]
                
                for release in recent_releases:
                    with self.metrics_lock:
                        # Assume production environment for now
                        self.deployment_frequency.labels(
                            owner=owner, repo=repo_name, environment='production'
                        ).inc()
                        
        except Exception as e:
            logger.debug(f"Error collecting deployment metrics: {e}")
    
    def _collect_copilot_metrics(self, unit):
        """Collect GitHub Copilot metrics for an organization"""
        try:
            # Formatting url according to organization and team parameters
            if '/' in unit:
                org, team = unit.split('/', 1)
                url = f"https://api.github.com/orgs/{org}/teams/{team}/copilot/metrics"
            else:
                org = unit
                team = 'all'
                url = f"https://api.github.com/orgs/{org}/copilot/metrics"

            # Get recent Copilot metrics (last 28 days)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=28)
            
            # Iterate through each day to get daily metrics
            current_date = start_date
            while current_date <= end_date:
                date_str = current_date.strftime('%Y-%m-%d')
                
                # Get organization Copilot metrics for specific date
                copilot_data = self._api_request(
                    url,
                    params={'since': date_str, 'until': date_str}
                )
                
                if copilot_data and len(copilot_data) > 0:
                    daily_data = copilot_data[0]  # First day of data
                    self._process_copilot_daily_data(org, team, date_str, daily_data)
                
                current_date += timedelta(days=1)
                
        except Exception as e:
            logger.warning(f"Error collecting Copilot metrics for {org}: {e}")
            # Copilot metrics may not be available for all orgs

    def _process_copilot_daily_data(self, org, team, date_str, data):
        """Process daily Copilot metrics data"""
        try:
            with self.metrics_lock:
                # Basic user metrics
                self.copilot_active_users.labels(org=org, team=team, date=date_str).set(
                    data.get('total_active_users', 0)
                )
                self.copilot_engaged_users.labels(org=org, team=team, date=date_str).set(
                    data.get('total_engaged_users', 0)
                )
                
                # Code completions metrics
                completions = data.get('copilot_ide_code_completions', {})
                if completions:
                    self.copilot_completions_engaged_users.labels(org=org, team=team, date=date_str).set(
                        completions.get('total_engaged_users', 0)
                    )
                    
                    # Language-specific metrics
                    for lang_data in completions.get('languages', []):
                        language = lang_data.get('name', 'unknown')
                        self.copilot_completions_by_language.labels(
                            org=org, team=team, date=date_str, language=language
                        ).set(lang_data.get('total_engaged_users', 0))
                    
                    # Editor-specific metrics
                    for editor_data in completions.get('editors', []):
                        editor = editor_data.get('name', 'unknown')
                        self.copilot_completions_by_editor.labels(
                            org=org, team=team, date=date_str, editor=editor
                        ).set(editor_data.get('total_engaged_users', 0))
                        
                        # Model-specific metrics within editors
                        for model_data in editor_data.get('models', []):
                            model = model_data.get('name', 'unknown')
                            self.copilot_completions_by_model.labels(
                                org=org, team=team, date=date_str, model=model
                            ).set(model_data.get('total_engaged_users', 0))
                            
                            # Detailed suggestion/acceptance metrics
                            for lang_model_data in model_data.get('languages', []):
                                language = lang_model_data.get('name', 'unknown')
                                
                                suggestions = lang_model_data.get('total_code_suggestions', 0)
                                acceptances = lang_model_data.get('total_code_acceptances', 0)
                                lines_suggested = lang_model_data.get('total_code_lines_suggested', 0)
                                lines_accepted = lang_model_data.get('total_code_lines_accepted', 0)
                                
                                self.copilot_code_suggestions.labels(
                                    org=org, team=team, date=date_str, language=language, 
                                    editor=editor, model=model
                                ).set(suggestions)
                                
                                self.copilot_code_acceptances.labels(
                                    org=org, team=team, date=date_str, language=language, 
                                    editor=editor, model=model
                                ).set(acceptances)
                                
                                self.copilot_lines_suggested.labels(
                                    org=org, team=team, date=date_str, language=language, 
                                    editor=editor, model=model
                                ).set(lines_suggested)
                                
                                self.copilot_lines_accepted.labels(
                                    org=org, team=team, date=date_str, language=language, 
                                    editor=editor, model=model
                                ).set(lines_accepted)
                                
                                # Calculate productivity metrics
                                if suggestions > 0:
                                    acceptance_rate = (acceptances / suggestions) * 100
                                    self.copilot_acceptance_rate.labels(
                                        org=org, team=team, date=date_str, language=language, editor=editor
                                    ).set(acceptance_rate)
                                
                                if lines_suggested > 0:
                                    productivity_gain = (lines_accepted / lines_suggested) * 100
                                    self.copilot_productivity_gain.labels(
                                        org=org, team=team, date=date_str, language=language, editor=editor
                                    ).set(productivity_gain)
                
                # IDE Chat metrics
                ide_chat = data.get('copilot_ide_chat', {})
                if ide_chat:
                    self.copilot_chat_engaged_users.labels(org=org, team=team, date=date_str).set(
                        ide_chat.get('total_engaged_users', 0)
                    )
                    
                    for editor_data in ide_chat.get('editors', []):
                        editor = editor_data.get('name', 'unknown')
                        self.copilot_chat_by_editor.labels(
                            org=org, team=team, date=date_str, editor=editor
                        ).set(editor_data.get('total_engaged_users', 0))
                        
                        for model_data in editor_data.get('models', []):
                            model = model_data.get('name', 'unknown')
                            self.copilot_chat_by_model.labels(
                                org=org, team=team, date=date_str, editor=editor, model=model
                            ).set(model_data.get('total_engaged_users', 0))
                            
                            self.copilot_total_chats.labels(
                                org=org, team=team, date=date_str, editor=editor, model=model
                            ).set(model_data.get('total_chats', 0))
                            
                            self.copilot_chat_insertion_events.labels(
                                org=org, team=team, date=date_str, editor=editor, model=model
                            ).set(model_data.get('total_chat_insertion_events', 0))
                            
                            self.copilot_chat_copy_events.labels(
                                org=org, team=team, date=date_str, editor=editor, model=model
                            ).set(model_data.get('total_chat_copy_events', 0))
                
                # .com Chat metrics
                dotcom_chat = data.get('copilot_dotcom_chat', {})
                if dotcom_chat:
                    self.copilot_dotcom_chat_engaged_users.labels(org=org, team=team, date=date_str).set(
                        dotcom_chat.get('total_engaged_users', 0)
                    )
                    
                    for model_data in dotcom_chat.get('models', []):
                        model = model_data.get('name', 'unknown')
                        self.copilot_dotcom_chat_by_model.labels(
                            org=org, team=team, date=date_str, model=model
                        ).set(model_data.get('total_engaged_users', 0))
                        
                        self.copilot_dotcom_total_chats.labels(
                            org=org, team=team, date=date_str, model=model
                        ).set(model_data.get('total_chats', 0))
                
                # .com Pull Request metrics
                dotcom_pr = data.get('copilot_dotcom_pull_requests', {})
                if dotcom_pr:
                    self.copilot_dotcom_pr_engaged_users.labels(org=org, team=team, date=date_str).set(
                        dotcom_pr.get('total_engaged_users', 0)
                    )
                    
                    for repo_data in dotcom_pr.get('repositories', []):
                        repo_name = repo_data.get('name', 'unknown')
                        self.copilot_dotcom_pr_by_repo.labels(
                            org=org, team=team, date=date_str, repo=repo_name
                        ).set(repo_data.get('total_engaged_users', 0))
                        
                        for model_data in repo_data.get('models', []):
                            model = model_data.get('name', 'unknown')
                            self.copilot_dotcom_pr_by_model.labels(
                                org=org, team=team, date=date_str, repo=repo_name, model=model
                            ).set(model_data.get('total_engaged_users', 0))
                            
                            self.copilot_pr_summaries_created.labels(
                                org=org, team=team, date=date_str, repo=repo_name, model=model
                            ).set(model_data.get('total_pr_summaries_created', 0))
                            
        except Exception as e:
            logger.error(f"Error processing Copilot data for {org} on {date_str}: {e}")
    
    def _collect_commits_metrics(self, owner, repo_name, base_url):
        """Collect commit metrics including lines of code"""
        # Recent commits (last week)
        since = (datetime.now() - timedelta(days=7)).isoformat()
        commits = self._get_all_pages(f"{base_url}/commits", {"since": since})
        
        if commits:
            with self.metrics_lock:
                self.commits_last_week.labels(owner=owner, repo=repo_name).set(len(commits))
                
                for commit in commits:
                    author = commit.get('author', {}).get('login', 'unknown') if commit.get('author') else 'unknown'
                    self.commits.labels(owner=owner, repo=repo_name, author=author).inc()
                    self.total_commits_all_time.labels(owner=owner, repo=repo_name, author=author).inc()
                    
                    # Get detailed commit info for lines of code
                    commit_sha = commit.get('sha')
                    if commit_sha:
                        detailed_commit = self._api_request(f"{base_url}/commits/{commit_sha}")
                        if detailed_commit and detailed_commit.get('stats'):
                            additions = detailed_commit['stats'].get('additions', 0)
                            deletions = detailed_commit['stats'].get('deletions', 0)
                            
                            self.total_lines_added.labels(owner=owner, repo=repo_name, author=author).inc(additions)
                            self.total_lines_deleted.labels(owner=owner, repo=repo_name, author=author).inc(deletions)
        
        # Also collect historical commits for better total counts (last 30 days)
        since_month = (datetime.now() - timedelta(days=30)).isoformat()
        monthly_commits = self._get_all_pages(f"{base_url}/commits", {"since": since_month})
        
        if monthly_commits:
            for commit in monthly_commits:
                author = commit.get('author', {}).get('login', 'unknown') if commit.get('author') else 'unknown'
                with self.metrics_lock:
                    self.total_commits_all_time.labels(owner=owner, repo=repo_name, author=author).inc()
    
    def _collect_releases_metrics(self, owner, repo_name, base_url):
        """Collect release metrics"""
        releases = self._get_all_pages(f"{base_url}/releases")
        
        if releases:
            with self.metrics_lock:
                self.releases.labels(owner=owner, repo=repo_name).set(len(releases))
                
                # Latest release age
                if releases:
                    latest_release = releases[0]
                    published_at = datetime.fromisoformat(latest_release['published_at'].replace('Z', '+00:00'))
                    age_days = (datetime.now(published_at.tzinfo) - published_at).days
                    self.latest_release_age_days.labels(owner=owner, repo=repo_name).set(age_days)
                    
                    # Release downloads (compatible with basic exporter)
                    for release in releases:
                        for asset in release.get('assets', []):
                            self.release_downloads.labels(
                                owner=owner,
                                repo=repo_name,
                                release=release.get('name', ''),
                                asset=asset.get('name', ''),
                                tag=release.get('tag_name', ''),
                                created_at=asset.get('created_at', '')
                            ).set(asset.get('download_count', 0))
    
    def _collect_contributors_metrics(self, owner, repo_name, base_url):
        """Collect contributor metrics"""
        contributors = self._get_all_pages(f"{base_url}/contributors")
        
        if contributors:
            with self.metrics_lock:
                self.contributors.labels(owner=owner, repo=repo_name).set(len(contributors))
                
                for contributor in contributors:
                    login = contributor.get('login', 'unknown')
                    contributions = contributor.get('contributions', 0)
                    self.contributor_commits.labels(owner=owner, repo=repo_name, contributor=login).set(contributions)
    
    def collect_all_targets(self):
        """Collect metrics from all configured targets"""    
        # Collect repo metrics concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            futures = [executor.submit(self.collect_repo_metrics, repo) for repo in self.github_repos]
            concurrent.futures.wait(futures)
        
        # Collect Copilot metrics for organizations (if available)
        if self.copilot_token and self.copilot_units:
            logger.info("Collecting Copilot metrics")
            for unit in self.copilot_units:
                self._collect_copilot_metrics(unit)
    
    def collect_all_metrics(self):
        """Collect all GitHub metrics"""
        start_time = time.time()
        
        try:
            logger.info("Starting metrics collection...")
            self.collect_all_targets()
            
            duration = time.time() - start_time
            self.scrape_duration.observe(duration)
            logger.info(f"Metrics collection completed in {duration:.2f} seconds")
            
        except Exception as e:
            self.scrape_errors.inc()
            logger.error(f"Error during metrics collection: {e}")
    
    def run(self):
        """Start the exporter"""
        logger.info(f"Starting GitHub Exporter on port {self.port}")
        logger.info(f"Monitoring repos: {self.github_repos}")
        if self.copilot_token and self.copilot_units:
            logger.info(f"Monitoring Copilot units: {self.copilot_units}")
        logger.info(f"Scrape interval: {self.scrape_interval} seconds")
        logger.info(f"Concurrency: {self.concurrency}")
        
        start_http_server(self.port)
        
        # Initial collection
        self.collect_all_metrics()
        
        # Periodic collection
        while True:
            time.sleep(self.scrape_interval)
            self.collect_all_metrics()

if __name__ == "__main__":
    exporter = GitHubExporter()
    exporter.run()