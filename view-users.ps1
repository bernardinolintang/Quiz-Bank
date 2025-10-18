# View Database Users
Write-Host "📊 Viewing Users in Database..." -ForegroundColor Cyan

# Check if database is running
$dbReady = Test-NetConnection -ComputerName localhost -Port 5432 -InformationLevel Quiet -WarningAction SilentlyContinue
if (-not $dbReady) {
    Write-Host "❌ Database is not running on port 5432" -ForegroundColor Red
    Write-Host "Run .\start-database.ps1 first" -ForegroundColor Yellow
    exit 1
}

Write-Host "✅ Connected to database" -ForegroundColor Green
Write-Host "`n" + "="*60 -ForegroundColor Cyan
Write-Host "Querying users table..." -ForegroundColor White
Write-Host "="*60 + "`n" -ForegroundColor Cyan

# Query users table
docker exec backend-db-1 psql -U postgres -d quizbank -c "SELECT id, username, email, first_name, last_name, institution, role, created_at FROM users ORDER BY created_at DESC;"

Write-Host "`n" + "="*60 -ForegroundColor Cyan
Write-Host "User count:" -ForegroundColor White
docker exec backend-db-1 psql -U postgres -d quizbank -c "SELECT COUNT(*) as total_users FROM users;"
Write-Host "="*60 -ForegroundColor Cyan

Write-Host "`n💡 Tip: To see full details including password hashes:" -ForegroundColor Yellow
Write-Host "docker exec -it backend-db-1 psql -U postgres -d quizbank" -ForegroundColor Cyan
Write-Host "Then run: SELECT * FROM users;" -ForegroundColor Cyan
