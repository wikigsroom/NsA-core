param()
$ErrorActionPreference = 'Stop'
$HallCiRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
try {
    $HallSdkSource = @($env:ANDROID_HOME, $env:ANDROID_SDK_ROOT) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Select-Object -First 1
    if ([string]::IsNullOrWhiteSpace($HallSdkSource)) { throw 'The hosted runner must provide Android command-line tools' }
    $HallSdkManager = Join-Path $HallSdkSource 'cmdline-tools/latest/bin/sdkmanager.bat'
    if (-not (Test-Path -LiteralPath $HallSdkManager)) { throw 'The hosted runner has no sdkmanager.bat' }
    $HallCiSdk = Join-Path $HallCiRoot 'tools/hall/android-sdk'
    New-Item -ItemType Directory -Force $HallCiSdk | Out-Null
    $HallSourceLicenses = Join-Path $HallSdkSource 'licenses'
    if ((Test-Path -LiteralPath $HallSourceLicenses) -and -not (Test-Path -LiteralPath (Join-Path $HallCiSdk 'licenses'))) {
        Copy-Item -LiteralPath $HallSourceLicenses -Destination (Join-Path $HallCiSdk 'licenses') -Recurse
    }
    # Native SDK tools on a hosted Windows runner; newly installed packages
    # remain inside this checkout. No emulator or virtualization is started.
    1..100 | ForEach-Object { 'y' } | & $HallSdkManager "--sdk_root=$HallCiSdk" 'platforms;android-36' 'build-tools;36.0.0' 'platform-tools' 'ndk;27.2.12479018'
    if ($LASTEXITCODE -ne 0) { throw "Pinned Android SDK installation failed (exit $LASTEXITCODE)" }
    $HallCiNdk = Join-Path $HallCiSdk 'ndk/27.2.12479018'
    foreach ($HallPackage in @('platforms/android-36', 'build-tools/36.0.0', 'platform-tools', 'licenses', 'ndk/27.2.12479018/source.properties')) {
        if (-not (Test-Path -LiteralPath (Join-Path $HallCiSdk $HallPackage))) { throw "Missing pinned component: $HallPackage" }
    }
    "NSA_SDK_SOURCE=$HallCiSdk" | Out-File -LiteralPath $env:GITHUB_ENV -Encoding utf8 -Append
    "NSA_NDK_SOURCE=$HallCiNdk" | Out-File -LiteralPath $env:GITHUB_ENV -Encoding utf8 -Append
    Write-Output '::notice title=Android prerequisites::Prepared API 36, build tools 36.0.0 and NDK r27c inside the checkout.'
} catch {
    $HallCiError = $_.Exception.Message.Replace('%', '%25').Replace("`r", '%0D').Replace("`n", '%0A')
    Write-Output "::error title=Android prerequisites::$HallCiError"
    exit 1
}
