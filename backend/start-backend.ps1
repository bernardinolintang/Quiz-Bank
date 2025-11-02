# Start QuizArena Backend API
Write-Host "🚀 Starting QuizArena Backend API..." -ForegroundColor Green
Write-Host ""

# Check if database is running
Write-Host "📊 Checking database..." -ForegroundColor Cyan
$dbRunning = docker ps | Select-String "backend-db"

if (-not $dbRunning) {
    Write-Host "⚠️  Database not running. Starting PostgreSQL..." -ForegroundColor Yellow
    docker-compose up db -d
    Start-Sleep -Seconds 3
}

# Start Flask backend
Write-Host ""
Write-Host "🔧 Starting Flask backend on port 8000..." -ForegroundColor Cyan
Write-Host "   Backend API will be available at: http://localhost:8000" -ForegroundColor Green
Write-Host "   Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host ""

python -m backend.app
