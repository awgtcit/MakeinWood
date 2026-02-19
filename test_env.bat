@echo off
echo Testing .env check logic

if exist ".env" (
    echo TEST: .env file found
) else (
    echo TEST: .env NOT found
)

pause
