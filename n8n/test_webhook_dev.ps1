$opt = @{
    Uri = "http://192.168.20.128:5678/webhook-test/analyze"
    Method = "POST"
    ContentType = "application/json"
    Body = (Get-Content -Raw -Path "test_payload.json")
}

Write-Host "Sending to n8n TEST endpoint (Make sure you clicked 'Execute Workflow' in UI)..."
Invoke-RestMethod @opt
