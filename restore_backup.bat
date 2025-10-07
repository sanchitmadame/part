@echo off
echo PostgreSQL Backup Restoration Script
echo =====================================

REM Check if pg_restore is available
where pg_restore >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: pg_restore not found in PATH
    echo Please install PostgreSQL client tools first
    echo See: https://www.postgresql.org/download/windows/
    pause
    exit /b 1
)

echo Found pg_restore tool
echo.

REM Get database connection details
set /p DB_HOST="Enter database host (default: localhost): "
if "%DB_HOST%"=="" set DB_HOST=localhost

set /p DB_PORT="Enter database port (default: 5432): "
if "%DB_PORT%"=="" set DB_PORT=5432

set /p DB_USER="Enter database username: "
set /p DB_NAME="Enter database name: "

echo.
echo Connection Details:
echo Host: %DB_HOST%
echo Port: %DB_PORT%
echo User: %DB_USER%
echo Database: %DB_NAME%
echo.

set /p CONFIRM="Proceed with restoration? (y/n): "
if /i not "%CONFIRM%"=="y" (
    echo Restoration cancelled
    pause
    exit /b 0
)

echo.
echo Starting restoration...
echo.

REM Run pg_restore
pg_restore --host %DB_HOST% --port %DB_PORT% --username %DB_USER% --dbname %DB_NAME% --clean --verbose rewampnewdb_backup_20251001_113008.backup

if %ERRORLEVEL% EQU 0 (
    echo.
    echo =====================
    echo Restoration completed successfully!
    echo =====================
) else (
    echo.
    echo =====================
    echo Restoration completed with warnings/errors
    echo Check the output above for details
    echo =====================
)

echo.
pause
