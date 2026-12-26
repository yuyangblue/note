$ErrorActionPreference='Stop'
$notes='D:\29469\Documents\notes'
$local="$notes\数据结构\.agents\skills\whu-coursegrading"
$personal="$HOME\.codex\skills\whalepet-study"
$second="$notes\.agents\skills\whalepet-study"
$backup=Join-Path $PSScriptRoot ('备份-'+(Get-Date -Format yyyyMMdd-HHmmss))
foreach($dir in $personal,$second,$local){
 if((Get-Item -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint){throw $dir}
 $old=Get-Content -LiteralPath "$dir\SKILL.md" -Raw -Encoding UTF8
 if($dir -eq $local){if($old -notmatch 'name: whu-coursegrading' -or $old -notmatch 'TODO: Briefly'){throw "模板已变化，请检查 $dir"}}
 elseif($old -notmatch 'name: whalepet-study'){throw "请检查 $dir"}
}
New-Item -ItemType Directory -Path $backup|Out-Null
Copy-Item -LiteralPath "$personal\SKILL.md" -Destination "$backup\personal.md"
Copy-Item -LiteralPath "$local\SKILL.md" -Destination "$backup\template.md"
function Install-VerifiedFile($from,$to){
 Copy-Item -LiteralPath $from -Destination $to -Force
 if((Get-FileHash -LiteralPath $from).Hash -ne (Get-FileHash -LiteralPath $to).Hash){throw $to}
}
Install-VerifiedFile "$PSScriptRoot\whu-coursegrading\references\api_reference.md" "$local\references\api_reference.md"
Install-VerifiedFile "$PSScriptRoot\whu-coursegrading\SKILL.md" "$local\SKILL.md"
Install-VerifiedFile "$PSScriptRoot\whalepet-study\SKILL.md" "$personal\SKILL.md"
Move-Item -LiteralPath 'D:\29469\Documents\notes\.agents\skills\whalepet-study\SKILL.md' -Destination "$backup\notes.md"
Write-Output "已安装项目版 whu-coursegrading，保留个人版 whalepet-study 1.6。旧文件保存在 $backup"
