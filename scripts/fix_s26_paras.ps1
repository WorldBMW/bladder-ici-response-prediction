$ErrorActionPreference = 'Stop'
$doc = 'yTiCOOTIHFCbQ1LWI5j0TA7oXQW'
$rev = 16

$p1o = '生存队列。 耐药程序分的探索性预后分析基于三个队列：UC_GENOME（n=176，其中 153 例可评估生存）、TCGA-BLCA（n=408；非 ICI 队列，[17]；仅作转录组预后参考）与 GSE32894（[18]；n=308，224 例可评估生存）。三者随访时长与终点定义不同，结果按队列分别报告，不作合并。'
$p1n = '耐药程序分的探索性预后分析基于三个队列：UC_GENOME（n=176，其中 153 例可评估生存）、TCGA-BLCA（n=408，非 ICI 队列）[17]与 GSE32894（n=308，224 例可评估生存）[18]。三者随访时长与终点定义不同，结果按队列分别报告，不作合并。'

$p2o = '分析。 将耐药程序分（resistance_score）按队列内中位数分为高、低两组，用 Cox 比例风险回归[19]评估其与总生存的关联，报告 C-index、风险比（HR）与 log-rank p 值。临床增量价值通过比较临床基线模型与“临床基线 + 形态学/通路”嵌套模型的 C-index 及似然比检验 p 值判断。临床基线模型的协变量为年龄、病理分期（stage）与分级（grade）；三者均已在 TCGA-BLCA 中确认可用并纳入基线，以便排除形态学增量仅是在替代分期与分级信息。TCGA-BLCA 为非 ICI 治疗队列，其生存结果只作转录组预后方向的参考，不用于 ICI 应答结论的外推。'
$p2n = '耐药程序分（resistance_score）按队列内中位数分为高、低两组，用 Cox 比例风险回归[19]评估其与总生存的关联，报告 C-index、风险比（HR）与 log-rank p 值。临床增量的判断依据是：在年龄、病理分期（stage）与分级（grade）构成的临床基线模型之上加入形态学或通路特征后，C-index 是否提高、似然比检验是否显著；三个协变量均已在 TCGA-BLCA 中确认可用，纳入基线可排除形态学增量只是在替代分期与分级信息。TCGA-BLCA 为非 ICI 治疗队列，其生存结果只作转录组预后方向的参考，不用于 ICI 应答结论的外推。'

$ops = @(
    @('IirQdHUt7obstLx5c7E0HfHBX5c', $p1o, $p1n),
    @('MRCUdFIcRo9BzxxD5wi0mQQPXwg', $p2o, $p2n)
)

foreach ($op in $ops) {
    $out = & lark-cli docs +local-update --doc $doc --revision-id $rev --command str_replace --block-id $op[0] --pattern $op[1] --content $op[2]
    $j = ($out -join "`n") | ConvertFrom-Json
    if (-not $j.ok) { throw "replace failed: $($out -join ' ')" }
    $rev = [int]$j.data.command_result.new_revision_id
    Write-Output ("ok -> " + $rev)
}
