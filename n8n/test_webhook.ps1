$opt = @{
    Uri = "http://192.168.20.128:5678/webhook/analyze"
    Method = "POST"
    ContentType = "application/json"
    Body = (Get-Content -Raw -Path "test_payload.json")
}

Invoke-RestMethod @opt
