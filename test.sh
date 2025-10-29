#!/bin/bash

# GitHub Metrics Monitoring Stack - Unified Test Suite
# Comprehensive testing for both enhanced and basic GitHub exporters

# Remove strict error handling to allow tests to continue
# set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Test results
TESTS_PASSED=0
TESTS_FAILED=0
TOTAL_TESTS=0

# Configuration
GITHUB_EXPORTER_PORT=9171
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
NODE_EXPORTER_PORT=9100
CADVISOR_PORT=8080

# Helper functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
    ((TESTS_PASSED++))
    ((TOTAL_TESTS++))
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
    ((TESTS_FAILED++))
    ((TOTAL_TESTS++))
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_header() {
    echo ""
    echo -e "${PURPLE}========================================${NC}"
    echo -e "${PURPLE} $1${NC}"
    echo -e "${PURPLE}========================================${NC}"
    echo ""
}

log_section() {
    echo ""
    echo -e "${CYAN}=== $1 ===${NC}"
}

# Test service availability
test_service() {
    local service_name="$1"
    local port="$2"
    local path="$3"
    local expected_status="${4:-200}"
    
    log_info "Testing $service_name on port $port..."
    
    # Use curl with timeout instead of timeout command (more portable)
    if curl -f -s --max-time 10 --connect-timeout 5 "http://localhost:$port$path" > /dev/null 2>&1; then
        log_success "$service_name is accessible on port $port"
        return 0
    else
        log_error "$service_name is not accessible on port $port"
        log_info "  Check if the service is running: docker-compose ps"
        log_info "  Check service logs: docker-compose logs ${service_name,,}"
        return 1
    fi
}

# Test with detailed response analysis
test_service_detailed() {
    local service_name="$1"
    local port="$2"
    local path="$3"
    local test_func="$4"
    
    log_info "Testing $service_name functionality..."
    
    local response=$(curl -s --max-time 10 "http://localhost:$port$path" 2>/dev/null)
    local exit_code=$?
    
    if [ $exit_code -eq 0 ] && [ -n "$response" ]; then
        if [ -n "$test_func" ]; then
            # Call the test function and capture its return value
            if $test_func "$response"; then
                return 0
            else
                return 1
            fi
        else
            log_success "$service_name returned valid response"
            return 0
        fi
    else
        log_error "$service_name test failed (exit code: $exit_code)"
        return 1
    fi
}

# Test functions for specific services
test_github_exporter_response() {
    local response="$1"
    local metrics_count=$(echo "$response" | grep -c '^github_' || true)
    
    if [ "$metrics_count" -gt 0 ]; then
        log_success "GitHub Exporter: $metrics_count metrics found"
        
        # Show sample metrics
        echo "$response" | grep "github_repo_stars{" | head -3 | while read line; do
            echo "  📊 $line"
        done
        
        # Check rate limit metrics
        local rate_metrics=$(echo "$response" | grep -c "github_rate_" || true)
        if [ "$rate_metrics" -gt 0 ]; then
            log_info "Rate limit metrics: $rate_metrics found"
        fi
        return 0
    else
        log_error "No GitHub metrics found in response"
        return 1
    fi
}

test_prometheus_response() {
    local response="$1"
    
    # Test the response and capture both output and exit code
    local python_output
    python_output=$(echo "$response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    if data.get('status') == 'success' and 'data' in data:
        print('✅ Prometheus runtime info valid')
        if 'startTime' in data['data']:
            print('   Start time:', data['data']['startTime'])
        if 'storageRetention' in data['data']:
            print('   Retention:', data['data']['storageRetention'])
        print('PROMETHEUS_SUCCESS')
    else:
        print('❌ Invalid Prometheus response structure')
        print('PROMETHEUS_FAILED')
except Exception as e:
    print(f'❌ Failed to parse Prometheus response: {e}')
    print('PROMETHEUS_FAILED')
" 2>/dev/null)
    
    echo "$python_output"
    if echo "$python_output" | grep -q "PROMETHEUS_SUCCESS"; then
        log_success "Prometheus is responding correctly"
        return 0
    else
        log_error "Prometheus response invalid"
        return 1
    fi
}

test_grafana_response() {
    local response="$1"
    
    local grafana_output=$(echo "$response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    if 'version' in data:
        print('✅ Grafana version:', data['version'])
        if 'database' in data:
            print('   Database:', data['database'])
        print('SUCCESS')
    else:
        print('❌ Invalid Grafana response structure')
        print('FAILED')
except Exception as e:
    print(f'❌ Failed to parse Grafana response: {e}')
    print('FAILED')
" 2>/dev/null)
    
    echo "$grafana_output"
    if echo "$grafana_output" | grep -q "SUCCESS"; then
        log_success "Grafana health check passed"
        return 0
    else
        log_error "Grafana health check failed"
        return 1
    fi
}

# Test Docker services
test_docker_services() {
    log_section "Docker Services Status"
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "docker-compose not found"
        return 1
    fi
    
    log_info "Checking Docker Compose services..."
    docker-compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}" || {
        log_error "Failed to get Docker Compose status"
        return 1
    }
    
    # Check if any services are running
    local running_services=$(docker-compose ps --services --filter status=running | wc -l | tr -d ' ')
    if [ "$running_services" -gt 0 ]; then
        log_success "$running_services Docker services are running"
    else
        log_error "No Docker services are running"
    fi
}

# Test GitHub Exporter
test_github_exporter() {
    log_section "GitHub Exporter Tests"
    
    test_service "GitHub Exporter" "$GITHUB_EXPORTER_PORT" "/metrics"
    test_service_detailed "GitHub Exporter" "$GITHUB_EXPORTER_PORT" "/metrics" "test_github_exporter_response"
}

# Test Prometheus
test_prometheus() {
    log_section "Prometheus Tests"
    
    test_service "Prometheus" "$PROMETHEUS_PORT" "/-/healthy"
    test_service_detailed "Prometheus" "$PROMETHEUS_PORT" "/api/v1/status/runtimeinfo" "test_prometheus_response"
    
    # Test GitHub metrics query
    log_info "Testing Prometheus GitHub metrics query..."
    local query_response=$(curl -s "http://localhost:$PROMETHEUS_PORT/api/v1/query?query=github_repo_stars" 2>/dev/null)
    
    if echo "$query_response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    if data['status'] == 'success':
        results = data['data']['result']
        print(f'✅ Prometheus query successful - {len(results)} repositories found')
        for result in results[:3]:
            owner = result['metric'].get('owner', 'unknown')
            repo = result['metric'].get('repo', 'unknown')
            stars = result['value'][1]
            print(f'   {owner}/{repo}: {stars} stars')
        exit(0)
    else:
        print('❌ Prometheus query failed')
        exit(1)
except Exception as e:
    print(f'❌ Failed to parse Prometheus response: {e}')
    exit(1)
" 2>/dev/null; then
        log_success "Prometheus GitHub metrics query test passed"
    else
        log_error "Prometheus GitHub metrics query test failed"
    fi
    
    # Test targets
    log_info "Testing Prometheus targets..."
    local targets_response=$(curl -s "http://localhost:$PROMETHEUS_PORT/api/v1/targets" 2>/dev/null)
    
    local targets_output=$(echo "$targets_response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    active_targets = [t for t in data['data']['activeTargets'] if t['health'] == 'up']
    print(f'✅ {len(active_targets)} targets are UP')
    for target in active_targets:
        job = target['labels']['job']
        instance = target['labels']['instance']
        print(f'   {job}: {instance}')
    print('SUCCESS')
except Exception as e:
    print(f'❌ Failed to parse targets response: {e}')
    print('FAILED')
" 2>/dev/null)
    
    echo "$targets_output"
    if echo "$targets_output" | grep -q "SUCCESS"; then
        log_success "Prometheus targets test passed"
    else
        log_error "Prometheus targets test failed"
    fi
}

# Test Grafana
test_grafana() {
    log_section "Grafana Tests"
    
    test_service "Grafana" "$GRAFANA_PORT" "/api/health"
    test_service_detailed "Grafana" "$GRAFANA_PORT" "/api/health" "test_grafana_response"
    
    # Test datasources
    log_info "Testing Grafana datasources..."
    local ds_response=$(curl -s -u admin:admin123 "http://localhost:$GRAFANA_PORT/api/datasources" 2>/dev/null)
    
    if echo "$ds_response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    if isinstance(data, list):
        prometheus_ds = [ds for ds in data if ds['type'] == 'prometheus']
        if prometheus_ds:
            print(f'✅ Found {len(prometheus_ds)} Prometheus datasource(s)')
            for ds in prometheus_ds:
                print(f'   - {ds[\"name\"]}: {ds[\"url\"]}')
        else:
            print('❌ No Prometheus datasources found')
            exit(1)
    else:
        print('❌ Unexpected datasources response format')
        exit(1)
except Exception as e:
    print(f'❌ Failed to parse datasources: {e}')
    exit(1)
" 2>/dev/null; then
        log_success "Grafana datasources test passed"
    else
        log_error "Grafana datasources test failed"
    fi
    
    # Test dashboards
    log_info "Testing Grafana dashboards..."
    local dash_response=$(curl -s -u admin:admin123 "http://localhost:$GRAFANA_PORT/api/search?type=dash-db" 2>/dev/null)
    
    if echo "$dash_response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    github_dashboards = [d for d in data if 'github' in d['title'].lower()]
    if github_dashboards:
        print(f'✅ Found {len(github_dashboards)} GitHub dashboard(s):')
        for dash in github_dashboards:
            print(f'   - {dash[\"title\"]} (UID: {dash[\"uid\"]})')
    else:
        print('❌ No GitHub dashboards found')
        exit(1)
except Exception as e:
    print(f'❌ Failed to parse dashboards: {e}')
    exit(1)
" 2>/dev/null; then
        log_success "Grafana dashboards test passed"
    else
        log_error "Grafana dashboards test failed"
    fi
}

# Test optional services
test_optional_services() {
    log_section "Optional Services Tests"
    
    # Test Node Exporter
    if test_service "Node Exporter" "$NODE_EXPORTER_PORT" "/metrics" >/dev/null 2>&1; then
        log_success "Node Exporter is running"
    else
        log_warning "Node Exporter is not running (optional)"
    fi
    
    # Test cAdvisor
    if test_service "cAdvisor" "$CADVISOR_PORT" "/healthz" >/dev/null 2>&1; then
        log_success "cAdvisor is running"
    else
        log_warning "cAdvisor is not running (optional)"
    fi
}

# Test environment configuration
test_environment() {
    log_section "Environment Configuration"
    local env_tests_passed=0
    local env_tests_total=0
    
    # Test .env file exists
    if [ -f .env ]; then
        log_success ".env file found"
        ((env_tests_passed++))
    else
        log_error ".env file not found"
        log_info "  Create .env file from .env.example: cp .env.example .env"
        return 1
    fi
    ((env_tests_total++))
    
    # Source the .env file safely
    set -a  # automatically export all variables
    source .env 2>/dev/null || {
        log_error "Failed to source .env file"
        return 1
    }
    set +a
    
    # Test GitHub token
    if [ -n "$GITHUB_TOKEN" ] && [ "$GITHUB_TOKEN" != "your_github_token_here" ]; then
        log_success "GITHUB_TOKEN is configured"
        ((env_tests_passed++))
    else
        log_error "GITHUB_TOKEN is not properly configured"
        log_info "  Set your GitHub token in .env file"
    fi
    ((env_tests_total++))
    
    # Test repositories configuration
    if [ -n "$GITHUB_REPOS" ] && [ "$GITHUB_REPOS" != "owner/repo1,owner/repo2" ]; then
        log_success "GITHUB_REPOS is configured"
        local repo_count=$(echo "$GITHUB_REPOS" | tr ',' '\n' | wc -l | tr -d ' ')
        log_info "Monitoring $repo_count repositories: $GITHUB_REPOS"
        ((env_tests_passed++))
    else
        log_error "GITHUB_REPOS is not properly configured"
        log_info "  Set repositories to monitor in .env file (format: owner/repo1,owner/repo2)"
    fi
    ((env_tests_total++))
    
    # Test port configuration
    if [ -n "$EXPORTER_PORT" ]; then
        log_success "EXPORTER_PORT is configured: $EXPORTER_PORT"
        ((env_tests_passed++))
    else
        log_warning "EXPORTER_PORT not set, using default: 9171"
    fi
    ((env_tests_total++))
    
    # Update global test counters
    TESTS_PASSED=$((TESTS_PASSED + env_tests_passed))
    TESTS_FAILED=$((TESTS_FAILED + env_tests_total - env_tests_passed))
    TOTAL_TESTS=$((TOTAL_TESTS + env_tests_total))
    
    return $((env_tests_total - env_tests_passed))
}

# Performance test
test_performance() {
    log_section "Performance Tests"
    
    log_info "Testing GitHub Exporter response time..."
    local start_time=$(date +%s%N)
    curl -s "http://localhost:$GITHUB_EXPORTER_PORT/metrics" > /dev/null 2>&1
    local end_time=$(date +%s%N)
    local duration=$(( (end_time - start_time) / 1000000 )) # Convert to milliseconds
    
    if [ $duration -lt 5000 ]; then
        log_success "GitHub Exporter response time: ${duration}ms (good)"
    elif [ $duration -lt 10000 ]; then
        log_warning "GitHub Exporter response time: ${duration}ms (acceptable)"
    else
        log_error "GitHub Exporter response time: ${duration}ms (slow)"
    fi
}

# Main test execution
run_all_tests() {
    log_header "GitHub Metrics Monitoring Stack - Test Suite"
    
    # Reset counters
    TESTS_PASSED=0
    TESTS_FAILED=0
    TOTAL_TESTS=0
    
    # Run tests but don't exit on failures
    log_info "Starting comprehensive test suite..."
    echo ""
    
    # Test 1: Environment
    if test_environment; then
        log_info "Environment test completed"
    else
        log_warning "Environment test had issues"
    fi
    
    # Test 2: Docker Services
    if test_docker_services; then
        log_info "Docker services test completed"
    else
        log_warning "Docker services test had issues"
    fi
    
    # Test 3: GitHub Exporter
    if test_github_exporter; then
        log_info "GitHub Exporter test completed"
    else
        log_warning "GitHub Exporter test had issues"
    fi
    
    # Test 4: Prometheus
    if test_prometheus; then
        log_info "Prometheus test completed"
    else
        log_warning "Prometheus test had issues"
    fi
    
    # Test 5: Grafana
    if test_grafana; then
        log_info "Grafana test completed"
    else
        log_warning "Grafana test had issues"
    fi
    
    # Test 6: Optional Services
    if test_optional_services; then
        log_info "Optional services test completed"
    else
        log_warning "Optional services test had issues"
    fi
    
    # Test 7: Performance
    if test_performance; then
        log_info "Performance test completed"
    else
        log_warning "Performance test had issues"
    fi
    
    # Final summary
    log_header "Test Results Summary"
    echo -e "${BLUE}Total Tests:${NC} $TOTAL_TESTS"
    echo -e "${GREEN}Passed:${NC} $TESTS_PASSED"
    echo -e "${RED}Failed:${NC} $TESTS_FAILED"
    
    if [ $TOTAL_TESTS -eq 0 ]; then
        echo -e "${YELLOW}⚠️  No tests were executed. Check your configuration.${NC}"
        return 1
    fi
    
    local success_rate=$((TESTS_PASSED * 100 / TOTAL_TESTS))
    echo -e "${BLUE}Success Rate:${NC} ${success_rate}%"
    
    if [ $TESTS_FAILED -eq 0 ]; then
        echo ""
        echo -e "${GREEN}🎉 All tests passed! Your GitHub metrics monitoring stack is working correctly.${NC}"
        return 0
    elif [ $success_rate -ge 80 ]; then
        echo ""
        echo -e "${YELLOW}⚠️  Most tests passed ($success_rate%). Some minor issues detected.${NC}"
        return 1
    else
        echo ""
        echo -e "${RED}❌ Multiple tests failed ($success_rate% success). Please check the logs above for details.${NC}"
        return 1
    fi
}

# Quick test mode
run_quick_tests() {
    log_header "Quick API Test Suite"
    
    # Reset counters for quick tests
    TESTS_PASSED=0
    TESTS_FAILED=0
    TOTAL_TESTS=0
    
    log_section "Service Connectivity Tests"
    
    # Test each service and continue even if one fails
    if test_service "GitHub Exporter" "$GITHUB_EXPORTER_PORT" "/metrics"; then
        log_info "✓ GitHub Exporter connectivity confirmed"
    else
        log_warning "✗ GitHub Exporter connectivity failed"
    fi
    
    if test_service "Prometheus" "$PROMETHEUS_PORT" "/-/healthy"; then
        log_info "✓ Prometheus connectivity confirmed"
    else
        log_warning "✗ Prometheus connectivity failed"
    fi
    
    if test_service "Grafana" "$GRAFANA_PORT" "/api/health"; then
        log_info "✓ Grafana connectivity confirmed"
    else
        log_warning "✗ Grafana connectivity failed"
    fi
    
    log_section "Sample Data Validation"
    
    log_info "Fetching GitHub repository metrics sample..."
    local github_metrics=$(curl -s --max-time 10 "http://localhost:$GITHUB_EXPORTER_PORT/metrics" 2>/dev/null | grep "github_repo_stars{" | head -3)
    if [ -n "$github_metrics" ]; then
        log_success "GitHub repository metrics found:"
        echo "$github_metrics" | while IFS= read -r line; do
            echo "  📊 $line"
        done
        ((TESTS_PASSED++))
    else
        log_error "No GitHub repository metrics found"
        ((TESTS_FAILED++))
    fi
    ((TOTAL_TESTS++))
    
    log_info "Fetching rate limit metrics..."
    local rate_metrics=$(curl -s --max-time 10 "http://localhost:$GITHUB_EXPORTER_PORT/metrics" 2>/dev/null | grep "github_rate_" | head -2)
    if [ -n "$rate_metrics" ]; then
        log_success "Rate limit metrics found:"
        echo "$rate_metrics" | while IFS= read -r line; do
            echo "  📈 $line"
        done
        ((TESTS_PASSED++))
    else
        log_error "No rate limit metrics found"
        ((TESTS_FAILED++))
    fi
    ((TOTAL_TESTS++))
    
    # Quick test summary
    log_section "Quick Test Results"
    echo -e "${BLUE}Total Tests:${NC} $TOTAL_TESTS"
    echo -e "${GREEN}Passed:${NC} $TESTS_PASSED"
    echo -e "${RED}Failed:${NC} $TESTS_FAILED"
    
    if [ $TESTS_FAILED -eq 0 ]; then
        echo ""
        echo -e "${GREEN}🎉 Quick tests passed! Basic connectivity and data flow confirmed.${NC}"
        return 0
    else
        echo ""
        echo -e "${YELLOW}⚠️  Some quick tests failed. Run comprehensive tests for detailed analysis.${NC}"
        return 1
    fi
}

# Usage information
usage() {
    echo "GitHub Metrics Monitoring Stack - Test Suite"
    echo ""
    echo "Usage: $0 [MODE]"
    echo ""
    echo "Modes:"
    echo "  comprehensive  Run all comprehensive tests (default)"
    echo "  quick          Run quick connectivity tests"
    echo "  help           Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0               # Run comprehensive tests"
    echo "  $0 comprehensive # Run comprehensive tests"
    echo "  $0 quick         # Run quick tests"
    echo ""
}

# Main script logic
case "${1:-comprehensive}" in
    comprehensive)
        run_all_tests
        ;;
    quick)
        run_quick_tests
        ;;
    help|--help|-h)
        usage
        ;;
    *)
        echo "Unknown mode: $1"
        usage
        exit 1
        ;;
esac
