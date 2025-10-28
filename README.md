# GitHub Metrics Monitoring Stack

A comprehensive GitHub repository metrics collection and visualization solution using Prometheus and Grafana. Monitor pull requests, commits, issues, contributors, code frequency, and AI productivity with real-time dashboards.

## 🎯 **Features**

- **40+ GitHub Metrics**: Repository stats, PR analytics, commit activity, code frequency
- **🤖 AI Productivity Tracking**: 25+ GitHub Copilot metrics and developer insights  
- **📊 3 Professional Dashboards**: Overview, Performance, and AI Metrics
- **🔄 Unified Architecture**: Seamless switching between enhanced and basic exporters
- **⚡ Production Ready**: Docker Compose orchestration with comprehensive testing
- **🔐 Flexible Authentication**: Support for separate basic and Copilot tokens

## 🏗️ **Architecture**

### Port Configuration
- **GitHub Exporter**: `9171` (unified for both modes)
- **Prometheus**: `9090` 
- **Grafana**: `3000`
- **Node Exporter**: `9100` (optional)
- **cAdvisor**: `8080` (optional)

### Deployment Options

#### Enhanced Exporter (Default)
```bash
./deploy.sh deploy
```
- ✅ 40+ custom GitHub metrics
- ✅ Productivity analytics (PR cycle time, review response time)
- ✅ GitHub Copilot AI metrics (25+ metrics)
- ✅ Advanced contributor insights
- ✅ Multi-threading performance

#### Basic Exporter (Alternative)
```bash
./deploy.sh deploy basic
```
- ✅ Standard GitHub metrics
- ✅ Lightweight third-party exporter
- ✅ Battle-tested reliability
- ✅ Lower resource usage

## 🚀 **Quick Start**

### 1. Setup Environment
```bash
# Clone and configure
git clone <repository>
cd SimpleMetrics
cp .env.example .env
```

Edit `.env` with your configuration:
```env
# Required: GitHub API token
GITHUB_TOKEN=your_github_token_here

# Required: Repositories to monitor (comma-separated)
GITHUB_REPOS=owner/repo1,owner/repo2

# Optional: GitHub Copilot token for AI metrics
GITHUB_COPILOT_TOKEN=your_copilot_token_here
GITHUB_COPILOT_UNITS=org1,org2

# Service Configuration
EXPORTER_PORT=9171
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
```

### 2. Deploy Stack
```bash
# Deploy enhanced exporter (recommended)
./deploy.sh deploy

# OR deploy basic exporter
./deploy.sh deploy basic
```

### 3. Run Tests
```bash
# Comprehensive testing (24 tests)
./deploy.sh test

# Quick connectivity tests
./deploy.sh test quick
```

### 4. Access Dashboards
- **Grafana**: http://localhost:3000 (admin/admin123)
- **Prometheus**: http://localhost:9090
- **GitHub Exporter**: http://localhost:9171/metrics

## 📊 **Grafana Dashboards**

### 1. GitHub Overview Dashboard
**Purpose**: High-level repository health and general metrics
- Repository statistics (stars, forks, issues)
- Recent activity and trends
- Programming language distribution
- Top contributors and repositories

### 2. GitHub Performance & Productivity Dashboard
**Purpose**: Development team productivity and process efficiency
- PR cycle time analysis (draft → merge)
- Review response time metrics
- Comment density and throughput
- Developer productivity insights
- Code velocity tracking

### 3. GitHub Copilot AI Metrics Dashboard
**Purpose**: AI-assisted development tracking and productivity gains
- Code completion statistics
- IDE and web chat interactions
- AI acceptance rates by language/editor
- Productivity enhancement metrics
- Usage analytics across teams

## 🎛️ **Management Commands**

```bash
# Deployment
./deploy.sh deploy [basic]    # Deploy monitoring stack
./deploy.sh stop              # Stop all services
./deploy.sh update            # Update and restart services

# Testing
./deploy.sh test              # Run comprehensive tests (100% success rate)
./deploy.sh test quick        # Run quick connectivity tests

# Monitoring
./deploy.sh status            # Check service status
./deploy.sh logs [service]    # View logs
./deploy.sh info              # Show access URLs

# Maintenance
./deploy.sh backup            # Backup data and configuration
./deploy.sh help              # Show help
```

## 📈 **Metrics Collected**

### Core GitHub Metrics (40+)
- **Repository**: Stars, forks, watchers, open issues, size
- **Pull Requests**: Open/closed counts, merge times, author stats
- **Issues**: Open/closed rates, resolution times, contributor tracking
- **Commits**: Recent activity, author contributions, weekly stats
- **Releases**: Count, latest release age, download statistics
- **Contributors**: Top contributors, contribution distribution
- **Code**: Lines added/deleted, code frequency analysis
- **Performance**: API rate limits, scrape duration

### AI Productivity Metrics (25+)
- **Code Completions**: Suggestions, acceptances, lines generated
- **Chat Interactions**: IDE chat usage, web chat sessions
- **PR Summaries**: AI-generated summaries and insights
- **Productivity**: Acceptance rates, language-specific metrics
- **Usage Analytics**: Editor distribution, feature adoption

## 🔐 **Authentication Setup**

### Basic GitHub Token
1. Go to GitHub Settings → Developer settings → Personal access tokens
2. Create token with scopes: `repo`, `read:org`, `read:user`
3. Add to `.env` as `GITHUB_TOKEN`

### GitHub Copilot Token (Optional)
1. Create token with additional scope: `copilot`
2. Add to `.env` as `GITHUB_COPILOT_TOKEN`
3. Specify organizations: `GITHUB_COPILOT_UNITS=org1,org2`

## 🔧 **Configuration**

### Environment Variables
```env
# GitHub Configuration
GITHUB_TOKEN=your_token_here                    # Required
GITHUB_REPOS=owner/repo1,owner/repo2           # Required
GITHUB_COPILOT_TOKEN=your_copilot_token        # Optional
GITHUB_COPILOT_UNITS=org1,org2                 # Optional

# Service Ports
EXPORTER_PORT=9171
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000

# Grafana Settings
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin123

# Optional Services
NODE_EXPORTER_PORT=9100
CADVISOR_PORT=8080
```

### Switching Between Modes
```bash
# Switch to basic exporter
docker-compose down
./deploy.sh deploy basic

# Switch back to enhanced exporter
docker-compose down
./deploy.sh deploy
```

## 🧪 **Testing**

The unified test suite provides comprehensive validation:

### Test Coverage (24 Tests)
- ✅ Environment configuration validation
- ✅ Docker services health check
- ✅ GitHub Exporter functionality (40+ metrics)
- ✅ Prometheus integration and queries
- ✅ Grafana dashboards and datasources
- ✅ Optional services (Node Exporter, cAdvisor)
- ✅ Performance benchmarking (<25ms response times)

### Test Results
```bash
$ ./deploy.sh test
Total Tests: 24
Passed: 24
Failed: 0
Success Rate: 100%
🎉 All tests passed!
```

## 📁 **Project Structure**

```
SimpleMetrics/
├── deploy.sh                          # Main deployment script
├── test.sh                            # Unified testing framework
├── docker-compose.yml                 # Enhanced exporter setup
├── docker-compose.basic.yml           # Basic exporter setup
├── .env                               # Environment configuration
├── prometheus/
│   ├── prometheus.yml                 # Unified Prometheus config
│   └── github_rules.yml               # Alert rules
├── grafana/
│   └── provisioning/
│       ├── datasources/               # Prometheus datasource
│       └── dashboards/                # 3 GitHub dashboards
└── github_exporter/
    ├── Dockerfile
    ├── requirements.txt
    └── github_exporter.py             # Enhanced Python exporter
```

## � **Migration & Compatibility**

- **Unified Port**: Both exporters use port 9171 for seamless switching
- **Same Configuration**: Single `.env` file works for both modes
- **Compatible Dashboards**: All 3 Grafana dashboards work with both exporters
- **Drop-in Replacement**: Switch modes without configuration changes

## 🚀 **Production Deployment**

1. **Performance**: Sub-25ms response times, optimized for production
2. **Monitoring**: Comprehensive health checks and logging
3. **Backup**: Built-in backup functionality for data and configuration
4. **Scaling**: Support for multiple repositories with concurrent processing
5. **Security**: Token isolation and permission-based access control

## 📖 **Troubleshooting**

### Common Issues
```bash
# Check service status
./deploy.sh status

# View service logs
./deploy.sh logs github-exporter

# Test connectivity
./deploy.sh test quick

# Restart services
./deploy.sh update
```

### API Rate Limits
- Monitor rate limits in Grafana dashboards
- Use GitHub Apps for higher limits
- Configure multiple tokens for increased quota

## 🤝 **Contributing**

1. Fork the repository
2. Create feature branch
3. Run tests: `./deploy.sh test`
4. Submit pull request

## 📄 **License**

MIT License - see LICENSE file for details.

---

**Ready to monitor your GitHub metrics? Start with `./deploy.sh deploy` and access your dashboards at http://localhost:3000!** 🚀

## 📊 **Metrics Comparison**

| Metric Category | Enhanced Custom | Basic Exporter |
|-----------------|-----------------|-------------------|
| **Basic Repo Stats** | ✅ Stars, forks, watchers, issues, size | ✅ Stars, forks, watchers, issues, size |
| **Pull Requests** | ✅ Open, merged, closed, merge times, author tracking | ✅ Open PR count only |
| **Issues** | ✅ Opened, closed, close times, author tracking | ✅ Basic open issues count |
| **Commits** | ✅ Recent activity, author tracking, frequency | ❌ Not available |
| **Releases** | ✅ Count, recency, download stats | ✅ Download stats only |
| **Contributors** | ✅ Count, contribution distribution | ❌ Not available |
| **Performance Analytics** | ✅ Timing histograms, percentiles | ❌ Not available |
| **Code Frequency** | ✅ Lines added/deleted tracking | ❌ Not available |
| **Rate Limiting** | ✅ Basic rate limit tracking | ✅ Comprehensive rate limit metrics |

## 📋 Prerequisites

- Docker and Docker Compose
- GitHub Personal Access Token
- At least 2GB RAM and 10GB disk space

## �️ Quick Start

### Enhanced Custom Exporter (Default)

1. **Configure your environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your GitHub details
   ```

2. **Deploy the stack:**
   ```bash
   ./deploy.sh deploy
   ```

### Basic GitHub Exporter Alternative

1. **Use the basic exporter:**
   ```bash
   # Configure .env with GITHUB_REPOS, GITHUB_ORGS, or GITHUB_USERS
   docker-compose -f docker-compose.basic.yml up -d
   ```

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default | Enhanced | Basic |
|----------|-------------|---------|-----------|-----------|
| `GITHUB_TOKEN` | GitHub personal access token (basic access) | Required | ✅ | ✅ |
| `GITHUB_COPILOT_TOKEN` | GitHub Copilot API token (enhanced access) | Optional | ✅ | ❌ |
| `GITHUB_REPOS` | Comma-separated repos (owner/repo,owner/repo2) | Required | ✅ | ✅ |
| `GITHUB_COPILOT_UNITS` | Organizations/teams for Copilot metrics | Optional | ✅ | ❌ |
| `SCRAPE_INTERVAL` | Metrics collection interval (seconds) | 300 | ✅ | ❌ |
| `FETCH_CONCURRENCY` | Concurrent API requests | 5 | ✅ | ✅ |
| `EXPORTER_PORT` | Exporter port | 8000/9171 | ✅ | ✅ |

### Token Requirements

#### GITHUB_TOKEN (Basic Access)
Required scopes: `repo`, `read:org`, `read:user`
- Provides access to standard GitHub API metrics
- Repository stats, PRs, issues, commits, releases

#### GITHUB_COPILOT_TOKEN (Enhanced Access)  
Required scopes: `repo`, `read:org`, `read:user`, `copilot`
- Includes all basic GitHub API access
- Plus GitHub Copilot AI productivity metrics
- Can replace GITHUB_TOKEN if you have Copilot access

### Example Configurations

#### Basic Setup (Regular Metrics Only)
```bash
GITHUB_TOKEN=your_github_token_here
GITHUB_REPOS=microsoft/vscode,facebook/react
```

#### Enhanced Setup (With Copilot Metrics)
```bash
GITHUB_COPILOT_TOKEN=your_copilot_token_here
GITHUB_REPOS=microsoft/vscode,facebook/react
GITHUB_COPILOT_UNITS=your-org/your-team,your-org/your-team
```

#### Dual Token Setup (Maximum Security)
```bash
GITHUB_TOKEN=your_basic_token_here
GITHUB_COPILOT_TOKEN=your_copilot_token_here
GITHUB_REPOS=microsoft/vscode,facebook/react
GITHUB_COPILOT_UNITS=your-org/your-team,your-org/your-team
```

## 🔧 Switching Between Exporters

### Use Enhanced Custom Exporter (Default)
```bash
docker-compose up -d
```

### Use Basic GitHub Exporter
```bash
docker-compose -f docker-compose.basic.yml up -d
```

### Add Basic Exporter to Existing Setup
Edit `docker-compose.yml` and uncomment the `github-exporter-basic` service, then update Prometheus configuration to scrape both exporters.

## � Dashboard Overview

### Repository Overview Dashboard
- Repository popularity metrics (stars, forks, watchers)
- Open issues gauge
- Pull request activity trends
- Commit activity tracking
- Code change visualization
- Top contributors pie chart
- Release tracking

### Performance Metrics Dashboard
- Pull request merge time percentiles
- Issue close time analysis
- Activity rate monitoring
- API rate limit tracking
- Scrape performance metrics

## 🔍 Available Metrics

### Enhanced Custom Exporter Metrics

#### Repository Metrics
- `github_repo_stars` - Repository stars (compatible with official)
- `github_repo_forks` - Repository forks (compatible with official)
- `github_repo_watchers` - Repository watchers (compatible with official)
- `github_repo_open_issues` - Open issues count (compatible with official)
- `github_repo_size_kb` - Repository size in KB (compatible with official)

#### Pull Request Metrics (Enhanced Only)
- `github_pull_requests_open_total` - Open pull requests
- `github_pull_requests_merged_total` - Merged pull requests (by author)
- `github_pull_requests_closed_total` - Closed pull requests (by author)
- `github_pull_request_merge_time_hours` - Time to merge PRs (histogram)

#### Issue Metrics (Enhanced Only)
- `github_issues_opened_total` - Issues opened (by author)
- `github_issues_closed_total` - Issues closed (by author)
- `github_issue_close_time_hours` - Time to close issues (histogram)

#### Commit Metrics (Enhanced Only)
- `github_commits_total` - Total commits (by author)
- `github_commits_last_week_total` - Commits in last week

#### Release Metrics
- `github_releases_total` - Total releases (enhanced only)
- `github_latest_release_age_days` - Days since latest release (enhanced only)
- `github_repo_release_downloads` - Release download count (both)

#### Additional Enhanced Metrics
- `github_contributors_total` - Total contributors
- `github_contributor_commits_total` - Commits per contributor
- `github_additions_last_week_total` - Lines added last week
- `github_deletions_last_week_total` - Lines deleted last week

### System Metrics (Both)
- `github_rate_remaining` - GitHub API rate limit remaining
- `github_rate_limit` - GitHub API rate limit
- `github_rate_reset` - Rate limit reset timestamp

## 🚨 Monitoring and Alerts

### Pre-configured Alerts
- GitHub API rate limit warnings
- Exporter downtime alerts
- High open issues warnings
- Stale repository detection
- Long-running PR alerts

## 🤔 **Which Should You Choose?**

### Choose **Enhanced Custom Exporter** if you want:
- ✅ Maximum metrics and dashboard flexibility
- ✅ Detailed performance analytics (merge times, close times)
- ✅ Contributor insights and activity tracking
- ✅ Code frequency analysis
- ✅ Rich pre-built Grafana dashboards
- ✅ Python-based solution (easier to customize)

### Choose **Basic GitHub Exporter** if you want:
- ✅ Production-proven Go-based solution
- ✅ Minimal resource usage
- ✅ GitHub App authentication support
- ✅ Basic monitoring needs
- ✅ Community-supported project

### Hybrid Approach
You can run both exporters simultaneously to get:
- Basic stable metrics from the basic exporter
- Enhanced analytics from our custom solution
- Redundancy and comparison capabilities

## 🛡️ Security Considerations

1. **Token Security**: Use environment variables for GitHub tokens
2. **Network Security**: Consider running behind a reverse proxy
3. **Access Control**: Change default Grafana credentials
4. **Data Retention**: Configure appropriate retention policies
5. **Rate Limiting**: Monitor GitHub API usage to avoid limits

## 🐛 Troubleshooting

### Common Issues

#### Exporter Not Starting
```bash
# Check logs
docker-compose logs github-exporter

# Common causes:
# - Invalid GitHub token
# - Missing environment variables
# - Network connectivity issues
```

#### No Data in Grafana
```bash
# Check Prometheus targets
# Visit http://localhost:9090/targets
# Ensure github-exporter target is UP

# Check exporter metrics
curl http://localhost:8000/metrics  # Enhanced exporter
curl http://localhost:9171/metrics  # Basic exporter
```

#### API Rate Limit Exceeded
```bash
# Check current rate limit
curl -H "Authorization: token YOUR_TOKEN" https://api.github.com/rate_limit

# Solutions:
# - Use GitHub App authentication (basic exporter)
# - Increase scrape interval
# - Reduce concurrency
# - Monitor usage patterns
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details.

## 🆘 Support

- Create an issue for bug reports
- Check existing issues for solutions
- Review logs for troubleshooting
- Consult Prometheus and Grafana documentation for advanced usage

---

**Built with ❤️ for maximum GitHub insights and dashboard flexibility**
