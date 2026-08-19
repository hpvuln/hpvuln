python build_hpvuln.py
Get-ChildItem -Path C:\Users\VIJAY\Downloads\HPVuln\domains\web -Directory | ForEach-Object {
    $targetPath = $_.FullName
    $srcApp = Join-Path $targetPath "app.py"
    $destApp = Join-Path $targetPath "app\app.py"
    if (Test-Path $srcApp) {
        Move-Item -Path $srcApp -Destination $destApp -Force
    }
}
