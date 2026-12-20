$ErrorActionPreference = 'Stop'
$doc = 'yTiCOOTIHFCbQ1LWI5j0TA7oXQW'
$rev = 13

$ops = @(
    @('E1CmdEacxoOirNxwaxe0KG7kXMe', '外部队列与数据可得性。 ', ''),
    @('TwczdAiSookIG0xUKgS0TDIhX0d', '批次校正与归因设计。 ', ''),
    @('TwczdAiSookIG0xUKgS0TDIhX0d', '需要强调，0 填充条件下的 AUC 在本节只作伪影参照，不作性能估计，也不作为泛化能力的下界。', '① 的 AUC 只用于与其余三种策略对照，不构成性能估计，也不构成泛化能力的下界。')
)

foreach ($op in $ops) {
    $out = & lark-cli docs +local-update --doc $doc --revision-id $rev --command str_replace --block-id $op[0] --pattern $op[1] --content $op[2]
    $j = ($out -join "`n") | ConvertFrom-Json
    if (-not $j.ok) { throw "replace failed: $($out -join ' ')" }
    $rev = [int]$j.data.command_result.new_revision_id
    Write-Output ("ok -> " + $rev)
}
