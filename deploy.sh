#!/bin/bash

# GitHub Metrics Dashboard - Deployment Script
# This script helps deploy and manage the GitHub metrics monitoring stack

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if required commands exist
check_dependencies() {
    print_status "Checking dependencies..."
    
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    print_status "Dependencies check passed ✓"
}

# Function to check environment configuration
check_env() {
    print_status "Checking environment configuration..."
    
    if [ ! -f .env ]; then
        print_error ".env file not found. Please copy .env.example to .env and configure it."
        exit 1
    fi
    
    # Check required variables
    source .env
    
    if [ -z "$GITHUB_TOKEN" ] || [ "$GITHUB_TOKEN" = "your_github_token_here" ]; then
        print_error "GITHUB_TOKEN is not set in .env file"
        exit 1
    fi
    
    if [ -z "$GITHUB_REPOS" ] || [ "$GITHUB_REPOS" = "owner/repo1,owner/repo2" ]; then
        print_error "GITHUB_REPOS is not set in .env file"
        exit 1
    fi
    
    print_status "Environment configuration check passed ✓"
}

# Function to test GitHub API connectivity
test_github_api() {
    print_status "Testing GitHub API connectivity..."
    
    source .env
    
    # Get the first repository from the list for testing
    FIRST_REPO=$(echo "$GITHUB_REPOS" | cut -d',' -f1)
    
    if [ -z "$FIRST_REPO" ]; then
        print_error "No repositories configured in GITHUB_REPOS"
        exit 1
    fi
    
    response=$(curl -s -H "Authorization: token $GITHUB_TOKEN" \
        -w "%{http_code}" \
        "https://api.github.com/repos/$FIRST_REPO" \
        -o /tmp/github_test_response.json)
    
    if [ "$response" -eq 200 ]; then
        print_status "GitHub API connectivity test passed ✓ (tested with $FIRST_REPO)"
    elif [ "$response" -eq 401 ]; then
        print_error "GitHub API authentication failed. Please check your token."
        exit 1
    elif [ "$response" -eq 404 ]; then
        print_error "Repository $FIRST_REPO not found or not accessible."
        exit 1
    else
        print_error "GitHub API test failed with status code: $response"
        exit 1
    fi
    
    # Clean up
    rm -f /tmp/github_test_response.json
}

# Function to deploy the stack
deploy() {
    local mode="${1:-enhanced}"
    local compose_file="docker-compose.yml"
    
    if [ "$mode" = "basic" ]; then
        compose_file="docker-compose.basic.yml"
        print_status "Deploying GitHub Metrics Dashboard (Basic GitHub Exporter)..."
    else
        print_status "Deploying GitHub Metrics Dashboard (Enhanced GitHub Exporter)..."
    fi
    
    # Pull latest images
    print_status "Pulling Docker images..."
    docker-compose -f "$compose_file" pull
    
    # Build and start services
    print_status "Building and starting services..."
    docker-compose -f "$compose_file" up -d --build
    
    # Wait for services to be ready
    print_status "Waiting for services to start..."
    sleep 30
    
    # Check service health
    check_services "$mode"
    
    print_status "Deployment completed! 🚀"
    print_info
}

# Function to check service health
check_services() {
    local mode="${1:-enhanced}"
    print_status "Checking service health..."
    
    # Check if containers are running
    if ! docker-compose ps | grep -q "Up"; then
        print_error "Some services are not running. Check logs with: docker-compose logs"
        exit 1
    fi
    
    # Check GitHub exporter (unified port 9171)
    if curl -f -s http://localhost:9171/metrics > /dev/null; then
        if [ "$mode" = "basic" ]; then
            print_status "GitHub Exporter (Basic) is healthy ✓"
        else
            print_status "GitHub Exporter (Enhanced) is healthy ✓"
        fi
    else
        print_warning "GitHub Exporter health check failed"
    fi
    
    # Check Prometheus
    if curl -f -s http://localhost:9090/-/healthy > /dev/null; then
        print_status "Prometheus is healthy ✓"
    else
        print_warning "Prometheus health check failed"
    fi
    
    # Check Grafana
    if curl -f -s http://localhost:3000/api/health > /dev/null; then
        print_status "Grafana is healthy ✓"
    else
        print_warning "Grafana health check failed"
    fi
}

# Function to show access information
print_info() {
    echo ""
    print_status "=== GitHub Metrics Dashboard Access Information ==="
    echo ""
    echo "🎯 Grafana Dashboard:    http://localhost:3000"
    echo "   Username: admin"
    echo "   Password: admin123"
    echo ""
    echo "📊 Prometheus:           http://localhost:9090"
    echo "🔧 GitHub Exporter:      http://localhost:8000/metrics"
    echo ""
    print_status "Available Dashboards:"
    echo "   • GitHub Repository Overview"
    echo "   • GitHub Performance Metrics"
    echo ""
    print_status "Useful Commands:"
    echo "   • View logs:           docker-compose logs -f"
    echo "   • Stop services:       docker-compose down"
    echo "   • Update services:     docker-compose pull && docker-compose up -d"
    echo "   • Restart service:     docker-compose restart <service-name>"
    echo ""
}

# Function to stop services
stop() {
    print_status "Stopping GitHub Metrics Dashboard..."
    docker-compose down
    print_status "Services stopped ✓"
}

# Function to show logs
logs() {
    if [ -n "$1" ]; then
        docker-compose logs -f "$1"
    else
        docker-compose logs -f
    fi
}

# Function to update services
update() {
    print_status "Updating GitHub Metrics Dashboard..."
    docker-compose pull
    docker-compose up -d --force-recreate
    print_status "Update completed ✓"
}

# Function to backup data
backup() {
    print_status "Creating backup..."
    timestamp=$(date +%Y%m%d_%H%M%S)
    backup_dir="backup_$timestamp"
    mkdir -p "$backup_dir"
    
    # Backup Prometheus data
    docker run --rm -v "$(pwd)":/backup -v simplemetrics_prometheus-data:/data alpine tar czf /backup/$backup_dir/prometheus-data.tar.gz -C /data .
    
    # Backup Grafana data
    docker run --rm -v "$(pwd)":/backup -v simplemetrics_grafana-data:/data alpine tar czf /backup/$backup_dir/grafana-data.tar.gz -C /data .
    
    # Backup configuration
    cp -r prometheus grafana docker-compose.yml .env.example "$backup_dir/"
    
    print_status "Backup created in $backup_dir ✓"
}

# Function to show usage
usage() {
    echo "GitHub Metrics Dashboard Management Script"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  deploy [basic]  Deploy the complete monitoring stack"
    echo "                  - deploy: Use enhanced GitHub exporter (default)"
    echo "                  - deploy basic: Use basic third-party GitHub exporter"
    echo "  test [mode]     Run comprehensive tests"
    echo "                  - test: Run comprehensive tests (default)"
    echo "                  - test quick: Run quick connectivity tests"
    echo "  stop            Stop all services"
    echo "  logs            Show logs for all services (or specify service name)"
    echo "  update          Update and restart services"
    echo "  backup          Create a backup of data and configuration"
    echo "  status          Check service status"
    echo "  info            Show access information"
    echo "  help            Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 deploy         # Deploy with enhanced exporter"
    echo "  $0 deploy basic   # Deploy with basic exporter"
    echo "  $0 test           # Run comprehensive tests"
    echo "  $0 test quick     # Run quick tests"
    echo "  $0 logs github-exporter"
    echo "  $0 stop"
    echo ""
}

# Main script logic
case "${1:-}" in
    deploy)
        check_dependencies
        check_env
        test_github_api
        deploy "$2"
        ;;
    test)
        check_dependencies
        print_status "Running comprehensive tests..."
        ./test.sh "${2:-comprehensive}"
        ;;
    status)
        check_services "$2"
        ;;
    stop)
        stop
        ;;
    logs)
        logs "$2"
        ;;
    update)
        update
        ;;
    backup)
        backup
        ;;
    info)
        print_info
        ;;
    help|--help|-h)
        usage
        ;;
    *)
        usage
        exit 1
        ;;
esac