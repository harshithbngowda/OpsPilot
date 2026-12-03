param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("up", "down", "status", "restore", "fault-django-stop", "fault-500", "fault-502", "fault-db-stop", "fault-high-cpu", "fault-health")]
    [string]$Action
)

$ErrorActionPreference = "Stop"
$ComposeFile = Join-Path $PSScriptRoot "..\lab\docker-compose.yml"
$ProjectName = "opspilot-lab"

switch ($Action) {
    "up" {
        docker compose -p $ProjectName -f $ComposeFile up -d --build
    }
    "down" {
        docker compose -p $ProjectName -f $ComposeFile down
    }
    "status" {
        docker compose -p $ProjectName -f $ComposeFile ps
    }
    "restore" {
        Write-Host "Restoring OpsPilot lab to healthy state..."
        docker compose -p $ProjectName -f $ComposeFile up -d
        docker exec opspilot-lab-django rm -f /tmp/opspilot_fault_mode 2>$null
        Start-Sleep -Seconds 3
        docker compose -p $ProjectName -f $ComposeFile ps
    }
    "fault-django-stop" {
        Write-Host "Simulating Scenario 1: Stopping django_app container..."
        docker compose -p $ProjectName -f $ComposeFile stop django_app
    }
    "fault-502" {
        Write-Host "Simulating Scenario 3: Nginx 502 Bad Gateway (stopping django_app upstream)..."
        docker compose -p $ProjectName -f $ComposeFile stop django_app
    }
    "fault-500" {
        Write-Host "Simulating Scenario 2: Django HTTP 500..."
        docker exec opspilot-lab-django sh -c "echo http_500 > /tmp/opspilot_fault_mode"
    }
    "fault-db-stop" {
        Write-Host "Simulating Scenario 4: Stopping lab_postgres..."
        docker compose -p $ProjectName -f $ComposeFile stop lab_postgres
    }
    "fault-high-cpu" {
        Write-Host "Simulating Scenario 5: Bounded high CPU mode in django_app..."
        docker exec opspilot-lab-django sh -c "echo high_cpu > /tmp/opspilot_fault_mode"
    }
    "fault-health" {
        Write-Host "Simulating Scenario 6: Health endpoint failure..."
        docker exec opspilot-lab-django sh -c "echo health_fail > /tmp/opspilot_fault_mode"
    }
}
