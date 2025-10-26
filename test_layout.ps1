# test_layout.ps1
# Quick integration test for /layout endpoints (extract -> rebuild -> download)
# Save at project root and run while the FastAPI server is running.

$ErrorActionPreference = "Stop"

$baseUrl = "http://127.0.0.1:8000/layout"
$sampleFile = "samples/sample_docx.docx"

Write-Host "=== 1) Extracting layout from $sampleFile ==="

# Build curl arguments as an array to avoid PowerShell parsing issues
$extractArgs = @(
    "-s",
    "-X", "POST",
    "$baseUrl/extract",
    "-H", "accept: application/json",
    "-H", "Content-Type: multipart/form-data",
    "-F", ("file=@{0}" -f $sampleFile),
    "--output", "layout.json"
)

# Run curl.exe with arguments
Write-Host "Running curl to extract layout..."
& curl.exe @extractArgs

if (Test-Path "layout.json") {
    Write-Host "✅ Layout saved to layout.json"
} else {
    Write-Host "❌ Failed to save layout.json"
    exit 1
}

Write-Host "`n=== 2) Rebuilding DOCX (server-side, returns filename) ==="

$rebuildArgs = @(
    "-s",
    "-X", "POST",
    "$baseUrl/rebuild",
    "-H", "Content-Type: application/json",
    "--data-binary", "@layout.json"
)

$response = & curl.exe @rebuildArgs
Write-Host "Server response:`n$response"

# Try to parse JSON to capture server filename
$serverFile = $null
try {
    $json = $response | ConvertFrom-Json -ErrorAction Stop
    $serverFile = $json.filename
    Write-Host "✅ Server saved file as: $serverFile"
} catch {
    Write-Warning "Could not parse rebuild response as JSON."
}

Write-Host "`n=== 3) Rebuilding and downloading directly ==="

$rebuildDownloadArgs = @(
    "-s",
    "-X", "POST",
    "$baseUrl/rebuild?download=true",
    "-H", "Content-Type: application/json",
    "--data-binary", "@layout.json",
    "--output", "rebuilt.docx"
)

& curl.exe @rebuildDownloadArgs

if (Test-Path "rebuilt.docx") {
    Write-Host "✅ Downloaded rebuilt.docx"
    # Optional: open file automatically
    Start-Process "rebuilt.docx"
} else {
    Write-Host "❌ Failed to download rebuilt.docx"
}

Write-Host "`n=== 4) Downloading previously saved file from server ==="
if ($serverFile) {
    $downloadArgs = @(
        "-s",
        "-X", "GET",
        "$baseUrl/download/$serverFile",
        "--output", "downloaded.docx"
    )
    & curl.exe @downloadArgs

    if (Test-Path "downloaded.docx") {
        Write-Host "✅ Successfully downloaded $serverFile as downloaded.docx"
    } else {
        Write-Host "❌ Failed to download $serverFile"
    }
} else {
    Write-Host "⚠️ Skipping step 4 (no serverFile parsed from rebuild response)"
}

Write-Host "`n🎉 All tests complete!"
