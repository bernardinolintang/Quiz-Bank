# Start QuizArena Streamlit Frontend
Write-Host "Starting QuizArena Streamlit Frontend..." -ForegroundColor Green

# Check if backend is accessible
Write-Host "Checking backend API..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -Method GET -TimeoutSec 3 -ErrorAction Stop
    Write-Host "Backend API is running!" -ForegroundColor Green
} catch {
    Write-Host "Warning: Backend API is not responding at http://localhost:8000" -ForegroundColor Yellow
    Write-Host "Please start the backend first: python backend/app.py" -ForegroundColor Yellow
}

# Navigate to frontend directory
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendPath = Join-Path $scriptPath "frontend"

if (Test-Path $frontendPath) {
    Set-Location $frontendPath
    Write-Host "Starting Streamlit from: $frontendPath" -ForegroundColor Cyan
    Write-Host "Frontend will be at: http://localhost:8501" -ForegroundColor Green
    Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
    Write-Host ""
    streamlit run Login.py --server.port 8501 --server.address localhost
} else {
    Write-Host "Error: frontend directory not found" -ForegroundColor Red
    exit 1
}
