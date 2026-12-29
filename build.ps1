$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$buildDirectory = Join-Path $PSScriptRoot 'build'
New-Item -ItemType Directory -Path $buildDirectory -Force | Out-Null

if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3.14 -m venv .venv }
    else { python -m venv .venv }
    if ($LASTEXITCODE -ne 0) { throw 'Python ortamı oluşturulamadı.' }
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Bağımlılıklar kurulamadı.' }
& $python -m unittest -q test_copier test_ui test_cli test_i18n_engine test_win_icon
if ($LASTEXITCODE -ne 0) { throw 'Testler başarısız.' }

$variants = @(
    [pscustomobject]@{
        Name = 'Sunucu-Kopyalama_v1.1.0_Bot'
        Entry = 'app.py'
        Subsystem = '--windowed'
        VersionFile = 'packaging/version_info_bot.txt'
        Description = 'Discord sunucu yapısı kopyalama - Bot sürümü'
    },
    [pscustomobject]@{
        Name = 'Sunucu-Kopyalama_v1.1.0_CLI'
        Entry = 'cli.py'
        Subsystem = '--console'
        VersionFile = 'packaging/version_info_cli.txt'
        Description = 'Discord sunucu yapısı kopyalama - Terminal sürümü'
    }
)

foreach ($variant in $variants) {
    $assets = (Join-Path $PSScriptRoot 'assets') + ';assets'
    $notices = (Join-Path $PSScriptRoot 'THIRD_PARTY_NOTICES.md') + ';.'
    $license = (Join-Path $PSScriptRoot 'LICENSE') + ';.'
    $icon = Join-Path $PSScriptRoot 'assets/app.ico'
    $version = Join-Path $PSScriptRoot $variant.VersionFile
    $entry = Join-Path $PSScriptRoot $variant.Entry
    & $python -m PyInstaller --noconfirm --onefile $variant.Subsystem --noupx --specpath $buildDirectory --add-data $assets --add-data $notices --add-data $license --icon $icon --version-file $version --name $variant.Name $entry
    if ($LASTEXITCODE -ne 0) { throw "EXE derlenemedi: $($variant.Name)" }

    $exeName = "$($variant.Name).exe"
    $exe = Join-Path $PSScriptRoot "dist\$exeName"
    if (-not (Test-Path -LiteralPath $exe)) { throw "EXE bulunamadı: $exe" }
    $info = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($exe)
    if ($info.ProductName -ne 'Sunucu Kopyalama' -or
        $info.FileVersion -ne '1.1.0.0' -or $info.ProductVersion -ne '1.1.0.0' -or
        $info.OriginalFilename -ne $exeName -or $info.FileDescription -ne $variant.Description -or
        $info.CompanyName -ne 'DevFrosty' -or [string]::IsNullOrWhiteSpace($info.LegalCopyright) -or
        [string]::IsNullOrWhiteSpace($info.Language)) {
        throw "EXE sürüm bilgileri eksik veya yanlış: $exeName"
    }

    if ($variant.Subsystem -eq '--console') {
        $check = (& $exe --self-check | Out-String) | ConvertFrom-Json
        if ($LASTEXITCODE -ne 0 -or $check.cli -ne 'ok' -or $check.auth_mode -ne 'bot' -or $check.network -ne 'not used') {
            throw "Terminal paket kontrolü başarısız: $exeName"
        }
    } else {
        $report = Join-Path $buildDirectory "$($variant.Name)-$([Guid]::NewGuid().ToString('N')).json"
        $process = Start-Process -FilePath $exe -ArgumentList @('--self-check', '--report', ('"{0}"' -f $report)) -WindowStyle Hidden -Wait -PassThru
        if ($process.ExitCode -ne 0) { throw "Paketlenmiş uygulama kontrolü başarısız: $exeName" }
        $check = Get-Content -LiteralPath $report -Raw | ConvertFrom-Json
        if ($check.auth_mode -ne 'bot' -or $check.gui -ne 'ok' -or $check.network -ne 'not used' -or ($check.languages -join ',') -ne 'tr,en') {
            throw "Paketlenmiş uygulama yanlış modda açıldı: $exeName"
        }
    }
    Write-Output "Hazır: $exe"
}
