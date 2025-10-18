# Start PostgreSQL Database
Write-Host "🗄️  Starting PostgreSQL Database..." -ForegroundColor Cyan

# Check if Docker Desktop is running
$dockerRunning = Get-Process "Docker Desktop" -ErrorAction SilentlyContinue
if (-not $dockerRunning) {
    Write-Host "⚠️  Docker Desktop is not running!" -ForegroundColor Yellow
    Write-Host "Please start Docker Desktop first, then run this script again." -ForegroundColor Yellow
    exit 1
}

# Start database container
Write-Host "Starting database container..." -ForegroundColor Green
docker-compose up -d db

# Wait for database to be ready
Write-Host "Waiting for database to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Check if database is accessible
$dbReady = Test-NetConnection -ComputerName localhost -Port 5432 -InformationLevel Quiet -WarningAction SilentlyContinue
if ($dbReady) {
    Write-Host "✅ Database is ready on localhost:5432" -ForegroundColor Green
    Write-Host "`nDatabase Details:" -ForegroundColor Cyan
    Write-Host "  Host: localhost" -ForegroundColor White
    Write-Host "  Port: 5432" -ForegroundColor White
    Write-Host "  Database: quizbank" -ForegroundColor White
    Write-Host "  Username: postgres" -ForegroundColor White
    Write-Host "  Password: postgres" -ForegroundColor White
} else {
    Write-Host "⚠️  Database is not accessible yet. Waiting longer..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    $dbReady = Test-NetConnection -ComputerName localhost -Port 5432 -InformationLevel Quiet -WarningAction SilentlyContinue
    if ($dbReady) {
        Write-Host "✅ Database is now ready!" -ForegroundColor Green
    } else {
        Write-Host "❌ Database failed to start. Check Docker logs:" -ForegroundColor Red
        Write-Host "docker-compose logs db" -ForegroundColor Yellow
        exit 1
    }
}

Write-Host "`n📊 To view database contents:" -ForegroundColor Cyan
Write-Host "docker exec -it backend-db-1 psql -U postgres -d quizbank" -ForegroundColor Yellow
Write-Host "`nTo see users table:" -ForegroundColor Cyan
Write-Host "SELECT * FROM users;" -ForegroundColor Yellow
