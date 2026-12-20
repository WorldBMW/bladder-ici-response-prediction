$ErrorActionPreference = 'Stop'
$doc = 'yTiCOOTIHFCbQ1LWI5j0TA7oXQW'
$rev = 18

$p1o = @'
为把通路程序的信号定位到具体细胞类型，使用 GSE135337（[20]；7 例患者的 8 份样本：7 例原发灶 BC1–BC7 与 1 例配对癌旁组织 BCN，共 42,823 个细胞），基于 scanpy[21] 按标准流程重注释：质控（n_genes∈[200,6000]、线粒体占比 pct_counts_mt<20%、基因至少在 3 个细胞中表达，保留 21,793 个基因）后得 42,455 个细胞；用 Scrublet（expected_doublet_rate=0.06，去除 doublet score 前 5%）去除 2,109 个双细胞（5.0%），最终保留 40,346 个细胞；随后标准化（log1p-CPM）→ 高变基因 2,000 → PCA（50 个主成分）→ 邻居（15） → UMAP → Leiden 聚类（resolution=0.8，19 个簇）。细胞类型注释基于各谱系经典 marker 在簇内的平均 log1p 表达与跨簇 z-score，采用层级判定：强阳性免疫谱系（z≥2 且绝对均值≥0.2）优先，否则 EPCAM/KRT8/KRT18 均值≥0.5 归为上皮，其余取合格者中 z 最高者。最终细胞群为 Epithelial_tumor（31,886，79.0%）、Neutrophil（5,094）、SPP1_macrophage（2,255）、T_cell（528，1.3%）、Macrophage（475）、Plasma（86）与 Smooth_muscle（22）；各簇 marker 表达随代码仓库一并提供。在每个细胞上计算 11 个通路程序的 ssGSEA 得分。为检验耐药程序的细胞类型特异性，构建表达分位匹配的随机基因集阴性对照：对每个程序从全基因组中抽取与其基因表达分布匹配的等量随机基因集，重复 500 次置换，计算 observed 得分相对随机零分布的 fold enrichment 与经验 p 值；经验 p 值按（更极端置换次数+1）/（总置换次数+1）计算。需说明：该阴性对照不能完全消除“基因集本身即细胞类型特异”的结构性偏倚，故高 fold 值在正文中按“细胞类型表达定位”解读；真正用于确立信号来源的是 fibroblast_caf 在肿瘤上皮（n=31,886）不富集的阴性对照。
'@

$p1n = @'
通路程序的细胞类型定位使用 GSE135337[20]：7 例患者的 8 份样本（7 例原发灶 BC1–BC7 与 1 例配对癌旁组织 BCN），共 42,823 个细胞。细胞基于 scanpy[21] 按标准流程重注释：质控保留 n_genes∈[200, 6000]、线粒体占比 pct_counts_mt<20%、至少在 3 个细胞中表达的基因，得 21,793 个基因、42,455 个细胞；Scrublet（expected_doublet_rate=0.06，去除 doublet score 前 5%）剔除 2,109 个双细胞（5.0%），余 40,346 个细胞；再经 log1p-CPM 标准化、2,000 个高变基因、50 个主成分的 PCA、15 个邻居、UMAP 与 Leiden 聚类（resolution=0.8）得到 19 个簇。细胞类型注释依据各谱系经典 marker 在簇内的平均 log1p 表达与跨簇 z-score 做层级判定：强阳性免疫谱系（z≥2 且绝对均值≥0.2）优先；否则 EPCAM/KRT8/KRT18 均值≥0.5 归为上皮；其余取合格者中 z 最高者。最终细胞群为 Epithelial_tumor（31,886，79.0%）、Neutrophil（5,094）、SPP1_macrophage（2,255）、T_cell（528，1.3%）、Macrophage（475）、Plasma（86）与 Smooth_muscle（22），各簇 marker 表达随代码仓库提供。每个细胞上计算 11 个通路程序的 ssGSEA 得分。为检验耐药程序的细胞类型特异性，构建表达分位匹配的随机基因集阴性对照：对每个程序从全基因组抽取与其基因表达分布匹配的等量随机基因集，置换 500 次，计算实测得分相对随机零分布的 fold enrichment 与经验 p 值，p =（更极端置换次数+1）/（置换总次数+1）。该阴性对照不能完全消除“基因集本身即细胞类型特异”的结构性偏倚，因此高 fold 值只按细胞类型表达定位解读；确立信号来源依靠的是 fibroblast_caf 在肿瘤上皮（n=31,886）不富集这一阴性对照。
'@

$p2o = @'
外部复现。 为检验细胞类型定位是否只成立于单一数据集，另取两个独立的膀胱癌单细胞队列：GSE169379（26 份样本）与 GSE222315（9 例肿瘤与 4 例正常组织）。两者各自独立注释（基于经典谱系 marker）、独立计算各程序 fold 富集与 500 次表达分位匹配置换，未做跨数据集合并与联合降维，以避免批次效应对 ssGSEA 分数的影响；由于分数尺度不可跨数据集比较，跨数据集只比较方向与显著性，不比较 fold 的绝对大小。判据设为 5 条：① fibroblast_caf、② endothelial、③ immune_exclusion 在肿瘤上皮不富集（阴性对照），④ myeloid 在巨噬细胞、⑤ myeloid 在 SPP1+ 巨噬细胞富集（阳性）；主结论要求这 5 条方向在 3 个数据集中一致。具体数值与数据集层面的判断见 3.7 与补充表 S10。
'@

$p2n = @'
细胞类型定位是否只成立于单一数据集，用两个独立的膀胱癌单细胞队列检验：GSE169379（26 份样本）与 GSE222315（9 例肿瘤与 4 例正常组织）。两者各自按经典谱系 marker 独立注释，独立计算各程序 fold 富集与 500 次表达分位匹配置换，未做跨数据集合并与联合降维，以避免批次效应对 ssGSEA 分数的影响；分数尺度不可跨数据集比较，因此只比较方向与显著性，不比较 fold 的绝对大小。判据设为 5 条：① fibroblast_caf、② endothelial、③ immune_exclusion 在肿瘤上皮不富集（阴性对照），④ myeloid 在巨噬细胞、⑤ myeloid 在 SPP1+ 巨噬细胞富集（阳性）；主结论要求这 5 条方向在 3 个数据集中一致。具体数值与数据集层面的判断见 3.7 与补充表 S10。
'@

$p3o = @'
bulk 层面的谱系富集评分。单细胞只能说明程序基因在哪类细胞中表达，不能说明整块肿瘤中程序信号随哪类细胞增多而升高。为此在 IMvigor210 bulk 转录组（n=348）上为 8 条谱系各构建 marker 富集评分：取该谱系 4–9 个经典标志基因（各谱系基因清单见补充表 S11），在 log2(CPM+1) 上取均值，得到每例的谱系评分。该评分是相对富集而非细胞比例：本研究亦尝试以 GSE169379（含 CAF 与内皮亚型）为参考谱做非负最小二乘去卷积，但 snRNA 参考与 bulk 的跨平台绝对尺度不可比、且上皮标志基因在核转录组中特异性不足（EPCAM 在上皮谱均值 63.7 CPM、在 CAF 谱 32.6 CPM，仅 2 倍），单一谱即可靠放大拟合全谱，估计退化为 CAF≈0.91，故不报告绝对比例，只做方向性推断（偏相关结果见补充表 S11）。
'@

$p3n = @'
单细胞只能说明程序基因在哪类细胞中表达，不能说明整块肿瘤中程序信号随哪类细胞增多而升高。为此在 IMvigor210 bulk 转录组（n=348）上为 8 条谱系各构建 marker 富集评分：取该谱系 4–9 个经典标志基因（各谱系基因清单见补充表 S11），在 log2(CPM+1) 上取均值，得到每例的谱系评分。该评分是相对富集而非细胞比例。以 GSE169379（含 CAF 与内皮亚型）为参考谱做非负最小二乘去卷积的尝试未能成立：snRNA 参考与 bulk 的跨平台绝对尺度不可比，且上皮标志基因在核转录组中特异性不足（EPCAM 在上皮谱均值 63.7 CPM、在 CAF 谱 32.6 CPM，仅相差 2 倍），单一谱即可放大拟合全谱，估计退化为 CAF≈0.91；因此不报告绝对比例，只做方向性推断（偏相关结果见补充表 S11）。
'@

$ops = @(
    @('QlMrdI3sPoYXtkxRQAN0OjDPXGe', $p1o.Trim(), $p1n.Trim()),
    @('GZ6gdbXdfoxXXNx61ug0TtmvXwg', $p2o.Trim(), $p2n.Trim()),
    @('GPZvdLp5uoaYTfxSLis0I97oXth', $p3o.Trim(), $p3n.Trim())
)

foreach ($op in $ops) {
    $out = & lark-cli docs +local-update --doc $doc --revision-id $rev --command str_replace --block-id $op[0] --pattern $op[1] --content $op[2]
    $j = ($out -join "`n") | ConvertFrom-Json
    if (-not $j.ok) { throw "replace failed on $($op[0]): $($out -join ' ')" }
    $rev = [int]$j.data.command_result.new_revision_id
    Write-Output ("ok " + $op[0] + " -> " + $rev)
}
