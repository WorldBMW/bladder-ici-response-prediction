$ErrorActionPreference = 'Stop'
$doc = 'yTiCOOTIHFCbQ1LWI5j0TA7oXQW'
$blk = 'E1CmdEacxoOirNxwaxe0KG7kXMe'
$rev = 10

function Do-Replace($revId, $pattern, $content) {
    $out = & lark-cli docs +local-update --doc $doc --revision-id $revId --command str_replace --block-id $blk --pattern $pattern --content $content
    $j = ($out -join "`n") | ConvertFrom-Json
    if (-not $j.ok) { throw "replace failed: $($out -join ' ')" }
    Write-Output ("rev " + $revId + " -> " + $j.data.command_result.new_revision_id + " ; " + $j.data.result)
    return [int]$j.data.command_result.new_revision_id
}

$oldLead = '外部队列与本节的设计意图。'
$newLead = '外部队列与数据可得性。'

$oldTail = '须先明确本节的定位：它不是报告 full 模型外部性能的高低，而是量化一个独立于本模型的问题——公开 ICI 队列的临床与生物标志物字段普遍不完整，含这些字段的模型一旦直接套用，缺失值的机械填充就会制造出与真实性能无关的外部 AUC。本节因此读出的是字段完整度如何塑造外部评估结果，而非模型能否泛化。'
$newTail = '公开 ICI 队列的临床与生物标志物字段普遍不完整，含这些字段的模型直接套用时，缺失值的机械填充即可制造出与真实性能无关的外部 AUC，其量级随可用字段的多少而变。'

$oldFix = '构成与数据来源见表 1 及其表注'
$newFix = '队列构成与数据来源见表 1 及其表注'

$rev = Do-Replace $rev $oldLead $newLead
$rev = Do-Replace $rev $oldTail $newTail
$rev = Do-Replace $rev $oldFix $newFix
Write-Output "final revision: $rev"
