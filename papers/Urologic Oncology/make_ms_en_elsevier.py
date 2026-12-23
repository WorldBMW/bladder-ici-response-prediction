# -*- coding: utf-8 -*-
"""生成 Elsevier 体例英文投稿稿（Urologic Oncology）。"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

OUT = Path(r'G:\predict\bladder-ici-response-prediction\papers\Urologic Oncology')
DOC = OUT / 'Manuscript_en_Elsevier.docx'
FIG = Path(r'G:\predict\bladder-ici-response-prediction\outputs\figures')

doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Cm(2.54)
sec.top_margin = sec.bottom_margin = Cm(2.54)

st = doc.styles['Normal']
st.font.name = 'Times New Roman'
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
st.paragraph_format.line_spacing = 2.0
st.paragraph_format.space_after = Pt(0)

# 连续行号
sectPr = sec._sectPr
ln = OxmlElement('w:lnNumType')
ln.set(qn('w:countBy'), '1')
ln.set(qn('w:restart'), 'continuous')
sectPr.append(ln)

# 页码
footer_p = sec.footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = footer_p.add_run()
fld = OxmlElement('w:fldSimple')
fld.set(qn('w:instr'), 'PAGE')
run._r.addnext(fld)


def p(text='', bold=False, italic=False, size=12, align=None, indent=0.0, space_after=0,
      spacing=2.0, keep=False):
    par = doc.add_paragraph()
    pf = par.paragraph_format
    pf.line_spacing = spacing
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Cm(indent)
    if align == 'center':
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'justify':
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if keep:
        pf.keep_with_next = True
    r = par.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    r.font.name = 'Times New Roman'
    return par


def h(text, size=12, space_before=12):
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(space_before)
    par.paragraph_format.space_after = Pt(4)
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.keep_with_next = True
    r = par.add_run(text)
    r.bold = True
    r.font.size = Pt(size)
    r.font.name = 'Times New Roman'
    return par


def table(header, rows, widths, caption, note=None, size=8.5):
    total = sum(widths)
    if total > 15.8:
        widths = [w * 15.8 / total for w in widths]
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(10)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.line_spacing = 1.2
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(caption)
    r.bold = True
    r.font.size = Pt(10)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for side in ('left', 'right'):
        el = OxmlElement(f'w:{side}')
        el.set(qn('w:w'), '60')
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tblPr.append(mar)
    for i, x in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ''
        par = c.paragraphs[0]
        par.paragraph_format.line_spacing = 1.0
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = par.add_run(str(x))
        rr.bold = True
        rr.font.size = Pt(size)
    # 表头重复
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement('w:tblHeader')
    trPr.append(th)
    for row in rows:
        cells = t.add_row().cells
        for i, x in enumerate(row):
            cells[i].text = ''
            par = cells[i].paragraphs[0]
            par.paragraph_format.line_spacing = 1.0
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER if i else WD_ALIGN_PARAGRAPH.LEFT
            rr = par.add_run(str(x))
            rr.font.size = Pt(size)
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
    if note:
        np_ = doc.add_paragraph()
        np_.paragraph_format.space_before = Pt(2)
        np_.paragraph_format.line_spacing = 1.2
        rr = np_.add_run(note)
        rr.font.size = Pt(8.5)


def figure(name, width=15.5, caption=''):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(6)
    par.add_run().add_picture(str(FIG / name), width=Cm(width))
    cp = doc.add_paragraph()
    cp.paragraph_format.line_spacing = 1.2
    cp.paragraph_format.space_after = Pt(8)
    rr = cp.add_run(caption)
    rr.font.size = Pt(9)


BODY = []


def bp(text, first=False):
    BODY.append(text)
    p(text, align='justify', indent=0.0 if first else 0.5)


# ============ 题名页 ============
p('Cellular source of a bulk immune-resistance score in bladder cancer: '
  'tissue composition dominates across three cohorts and bounds its use as a '
  'cross-cohort biomarker', bold=True, size=14, align='center', spacing=1.5)
p()
p('Running title: Composition, not tumour programme', size=11, align='center')
par = doc.add_paragraph()
par.alignment = WD_ALIGN_PARAGRAPH.CENTER
par.paragraph_format.line_spacing = 1.5
par.paragraph_format.space_after = Pt(10)
for txt, sup in [('Mingwei Bai', '1'), (', ', ''), ('Zhengmin Gu', '2'), (', ', ''),
                 ('Ye Zhang', '2'), (', ', ''), ('Zhiping Ni', '1'), (', ', ''),
                 ('Lang Guo', '3,*')]:
    r = par.add_run(txt)
    r.font.size = Pt(11)
    if sup:
        rs = par.add_run(sup)
        rs.font.superscript = True
        rs.font.size = Pt(11)

for txt in ['1  Jimei Technology Group Co., Ltd., Shenyang 110002, China',
            '2  Department of Medical Record Management, First Hospital of China Medical '
            'University, Shenyang 110002, China',
            '3  School of Pharmacy, Shenyang Medical College, Shenyang 110034, China']:
    ap = doc.add_paragraph()
    ap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ap.paragraph_format.line_spacing = 1.3
    ap.paragraph_format.space_after = Pt(0)
    r = ap.add_run(txt)
    r.font.size = Pt(10)
doc.add_paragraph()
p('*Corresponding author: Lang Guo, School of Pharmacy, Shenyang Medical College, '
  'Shenyang 110034, China. E-mail: guolang1016@symc.edu.cn', size=11, align='center',
  spacing=1.5, space_after=8)
p('Word count: abstract XXX; main text XXX; 5 tables; 4 figures; 21 references',
  size=11, align='center', spacing=1.5)

doc.add_page_break()

# ============ 摘要 ============
h('Abstract', space_before=0)

ABSTRACT = [
    ('Objectives: ', 'Bulk transcriptional resistance programmes are widely used as biomarkers of '
     'immune checkpoint inhibitor (ICI) benefit in bladder cancer, yet such a score is a mixture of '
     'several cell transcriptomes. We asked which compartment carries the score and whether that '
     'constrains its transportability.'),
    ('Methods: ', 'A factorial pseudo-bulk design was built in three independent single-cell RNA '
     'sequencing cohorts (GSE169379, 67,988 nuclei; GSE135337, 40,346 cells; GSE222315, 102,232 cells), '
     'perturbing epithelial fraction, stromal:immune architecture, tumour identity and IFN-gamma '
     'programme independently (144-180 conditions; 1,440-1,800 pseudo-bulk per cohort). Variance was '
     'partitioned by partial R-squared and exact Shapley values. Composition was then measured in three '
     'bulk cohorts (IMvigor210, n = 348; GSE176307, n = 88; TCGA-BLCA, n = 408) with platform-invariant '
     'relative marker scores, a four-block Shapley decomposition and a marker-masking test; a spike-in '
     'experiment quantified which part of composition is identifiable across platforms.'),
    ('Results: ', 'Composition accounted for 78.7%, 92.3% and 98.4% of score variance (3.7-, 11.9- and '
     '61.0-fold the tumour axis), and for 64.3%, 86.2% and 95.4% after ssGSEA rescoring. The dominant '
     'term was stromal:immune architecture (72.7-97.7%), not epithelial fraction (0.7-6.5%). In bulk '
     'tissue composition was the largest block (0.376, 0.401-0.424 and 0.424 of explained variance), '
     'score-composition coupling was rho = 0.718-0.816, and masking 21 overlapping marker genes changed '
     'rho by less than 0.04. Composition explained 1.9% and 2.5% of response variance versus 12.5% and '
     '17.1% for clinical variables, and epithelial-prominence strata did not replicate. Calibrated '
     'deconvolution recovered compartments (r = 0.96-0.99), but absolute fractions were not identifiable '
     'across platforms (interquartile range 0.000).'),
    ('Conclusions: ', 'The score reads tissue composition, chiefly stromal:immune architecture, rather '
     'than a tumour-intrinsic programme. This defines how it can be interpreted and why it does not '
     'transport as a cross-cohort ICI biomarker.'),
]
for lead, txt in ABSTRACT:
    par = doc.add_paragraph()
    par.paragraph_format.line_spacing = 2.0
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r1 = par.add_run(lead)
    r1.bold = True
    r1.font.size = Pt(12)
    r2 = par.add_run(txt)
    r2.font.size = Pt(12)
    BODY.append(txt)

p()
par = doc.add_paragraph()
par.paragraph_format.line_spacing = 2.0
r = par.add_run('Keywords: ')
r.bold = True
par.add_run('bladder cancer; immune checkpoint inhibitor; resistance programme; tumour '
            'microenvironment; stromal:immune architecture; single-cell RNA sequencing')

doc.add_page_break()

# ============ 引言 ============
h('1. Introduction', space_before=0)
bp('Urothelial carcinoma accounts for more than 90% of bladder cancer, the tenth most common '
   'malignancy worldwide [1]. Immune checkpoint inhibitors (ICI) have changed the management of '
   'advanced disease: atezolizumab and pembrolizumab were approved after platinum failure [2,3], '
   'first-line single-agent use in cisplatin-ineligible patients was later withdrawn when confirmatory '
   'trials missed their primary endpoint, and avelumab maintenance and platinum-based combination '
   'therapy have since consolidated the field [4,5]. Even among patients with high PD-L1 expression, '
   'however, objective response remains 20-30%, and most patients have primary resistance.')
bp('Available biomarkers are bulk or immunohistochemical readouts. PD-L1 immunohistochemistry is '
   'sensitive to antibody clone, threshold and intratumoural heterogeneity; tumour mutational burden '
   '(TMB) captures one dimension of a multi-cellular process [6,7]; and IFN-gamma [8], T cell exclusion '
   '[9] and gene-pair signatures [10] summarise the same mixture from different angles.')
bp('A bulk score is a weighted sum over the cell types in the specimen, so its behaviour depends on '
   'which compartment carries its variance. A tumour-intrinsic state should be stable across specimens '
   'that differ in cellularity; a non-malignant source moves with sampling site, tumour purity and cell '
   'proportions. Tumour purity is a recognised confounder of bulk immune signatures [11-13], but for any '
   'particular resistance score the size of the composition contribution, and which composition axis '
   'carries it, has not been quantified under controlled perturbation.')
bp('We therefore asked how much of the variance of a bulk ICI resistance score is attributable to tissue '
   'composition rather than tumour-cell state when the two are perturbed independently, which composition '
   'axis dominates, and whether the answer holds in bulk cohorts and bounds the score as a cross-cohort '
   'biomarker. The hypothesis, fixed before the factorial runs, was that composition would account for at '
   'least 50% of score variance and at least 1.5-fold the tumour axis in every cohort.')

# ============ 方法 ============
h('2. Materials and methods')
h('2.1. Data sources and ethics', size=11, space_before=8)
bp('Three single-cell RNA sequencing cohorts were used to build pseudo-bulk specimens: GSE169379 '
   '(single-nucleus RNA sequencing, 25 patients), GSE135337 (8 samples, 7 primary tumours and one paired '
   'normal tissue) and GSE222315 (13 samples, nine tumours and four normal tissues). Three bulk cohorts '
   'provided observational attribution: IMvigor210 (n = 348, atezolizumab), GSE176307 (n = 88, ICI '
   'treated, 86 with evaluable response) and TCGA-BLCA (n = 408, no ICI annotation) [19]. Accessions '
   'and use are summarised in Table 1.')
bp('This study is a secondary analysis of de-identified, publicly available data. No new human '
   'specimens were collected and no participant was contacted; '
   'in accordance with the institutional policy of the authors, such analyses are exempt from ethics '
   'committee approval and from informed consent, and all data were used within the terms of the '
   'original deposits.')
h('2.2. Resistance score', size=11, space_before=8)
bp('Nine pathway programmes (immune_effector, antigen presentation machinery, checkpoint, myeloid, '
   'fibroblast/CAF, endothelial, immune exclusion, T cell inflamed, proliferation) were scored by '
   'single-sample gene set enrichment on log2(counts per million + 1) matrices [14-16]. The resistance '
   'score is the mean of the myeloid, fibroblast/CAF, endothelial and immune exclusion programmes minus '
   'the mean of immune_effector and antigen presentation, that is, the net shift of barrier and myeloid '
   'programmes away from effector programmes. An ssGSEA implementation of the composite served as a '
   'scoring sensitivity analysis.')
h('2.3. Cell annotation', size=11, space_before=8)
bp('Cells were assigned to five compartments (epithelial, fibroblast, endothelial, myeloid, lymphoid) by '
   'the argmax of mean log2(CPM + 1) marker expression, with an assignment required to lead the runner-up '
   'by at least 0.15; cells below this margin were labelled ambiguous (2.2% in GSE222315). Annotation was '
   'cross-checked under three representations (absolute log2 CPM, within-cell ranks, gene-wise z scores), '
   'with concordant composition across all 13 GSE222315 samples, indicating that compartments were not a '
   'scoring artefact. Marker-based annotation is weaker than '
   'graph-based clustering and is acknowledged as a limitation.')
h('2.4. Factorial pseudo-bulk design', size=11, space_before=8)
bp('Four factors were perturbed independently: (i) epithelial fraction, four levels from 0.15 to 0.70 '
   '(five levels from 0.05 in GSE222315, whose specimens extend below 0.15); (ii) stromal:immune architecture, three prototypes (immune-hot, cohort-balanced, '
   'stroma-rich) that reweight the four non-epithelial pools while holding the epithelial fraction fixed; '
   '(iii) tumour identity, four epithelial states (basal, luminal, cycling, EMT/CDH12); (iv) IFN-gamma '
   'programme, three tertiles of the epithelial effector score. Each condition contributed 10 independent '
   'specimens of 5,000 cells drawn with replacement from the corresponding pools, giving 144 conditions '
   'and 1,440 pseudo-bulk specimens per cohort (180 conditions and 1,800 specimens in GSE222315). '
   'Tertiles were assigned by rank rather than by binning on the raw score, because sparse epithelial '
   'profiles contain many tied zero values, which a fixed-cutpoint binning would collapse into one stratum.')
h('2.5. Variance partitioning', size=11, space_before=8)
bp('For each cohort the score was regressed on the full design matrix (Type III partial R-squared), and '
   'variance was partitioned between the composition group (epithelial fraction plus architecture) and '
   'the tumour group (identity plus IFN-gamma) by exact Shapley values [20] over the two-group '
   'partition, and across the four factors individually. The share of composition is its Shapley value '
   'divided by the sum of both groups. Effect sizes are the span of the fitted score across factor levels '
   'divided by the within-cohort standard deviation.')
h('2.6. Spike-in calibration and identifiability', size=11, space_before=8)
bp('Ground-truth pseudo-bulk specimens were generated with known compartment fractions, and composition '
   'was estimated from a 400-gene signature selected for compartment specificity (maximum or '
   'second-highest mean CPM at least 1.5-fold above the next compartment, mean CPM at least 5), '
   'deconvolved by non-negative least squares and recalibrated by isotonic regression fitted on 100 '
   'specimens and evaluated on 200 held-out specimens. Acceptance was r of at least 0.85 and root mean '
   'square error of at most 0.08 per compartment.')
bp('Cross-platform identifiability was tested on raw IMvigor210 counts (31,086 genes) under five '
   'harmonisation schemes: CPM, gene-wise geometric-mean scaling, gene-wise z scores, panel-internal '
   'normalisation, and panel-internal normalisation followed by log transformation. A scheme was judged '
   'to have failed when the estimated epithelial fraction was virtually constant across specimens '
   '(interquartile range near zero), which indicates that the estimate reflects the platform offset '
   'rather than the specimen.')
h('2.7. Bulk attribution and masking', size=11, space_before=8)
bp('Because absolute fractions were not identifiable across platforms (Section 3.3), composition in bulk '
   'cohorts was represented by platform-invariant relative shares, an approach used previously to place '
   'immune phenotypes on a comparable scale [18]: marker means were z-scored within '
   'cohort and passed through a softmax over compartments. This proxy was validated against known '
   'composition in pseudo-bulk specimens (rho 0.913 for epithelial, 0.980 for stromal and 0.976 for '
   'immune share). Four blocks - composition, tumour state, IFN-gamma programme and clinical variables - '
   'were entered in a Shapley decomposition of the resistance score and, in the two ICI cohorts, of '
   'response.')
bp('Batch effects were handled by keeping every comparison within a platform rather than by empirical '
   'Bayes correction [17], which cannot restore scale lost between platforms. Twenty-one marker genes '
   'used to define composition are themselves members of the programme gene '
   'sets. To exclude definitional circularity, these genes were removed from the programme sets, the '
   'score and the shares were recomputed, and all couplings were re-estimated.')
h('2.8. Exploratory stratification and software', size=11, space_before=8)
bp('Stratification of response by epithelial prominence tertiles was pre-specified as exploratory and is '
   'reported irrespective of direction, in both the local and the official GSE176307 matrix. Analyses '
   'used Python 3.11 (numpy 2.0, pandas 2.2, scipy 1.14, scikit-learn 1.5). Code, design matrices and '
   'derived tables are available at '
   'https://github.com/worldbmw/bladder-ici-response-prediction and archived on Zenodo '
   '(DOI: 10.5281/zenodo.25547533); random seeds are '
   'fixed in the configuration file.')

# ============ 结果 ============
h('3. Results')
h('3.1. Cohorts', size=11, space_before=8)
bp('After quality control the three single-cell cohorts contributed 67,988 nuclei, 40,346 cells and '
   '102,232 cells (from 103,349); the last spans 13 specimens whose measured epithelial fractions ranged '
   'from 0.06% to 96.7%, nine of them below 15% (Table 1). The epithelial fraction in routinely collected '
   'bladder tissue is therefore often far below the 0.20-0.70 range that bulk analyses implicitly '
   'assume, so a composition-driven score varies widely at sampling.')

h('3.2. Composition dominates the score in all three cohorts', size=11, space_before=8)
bp('The factorial design explained almost all score variance (R-squared 0.995-0.998), and composition '
   'accounted for 78.7%, 92.3% and 98.4% of it, against 21.3%, 7.7% and 1.6% for the tumour axis '
   '(Table 2; Figure 1). The composition-to-tumour ratio was 3.69, 11.93 and 60.97, meeting the '
   'pre-specified criterion (share of at least 0.50 and 1.5-fold the tumour axis) in all three. Rescoring with ssGSEA preserved the direction and, in two cohorts, most of the '
   'magnitude (86.2% and 95.4%); in GSE169379 it fell to 64.3% (ratio 1.80), the thinnest margin in '
   'the study and our conservative estimate.')
bp('The score therefore behaves as a property of the specimen rather than of the malignant cell: changing '
   'only which non-malignant cells are present moves it several times more than changing tumour-cell '
   'state.')

h('3.3. Stromal:immune architecture, not epithelial fraction', size=11, space_before=8)
bp('Decomposing composition into its two axes showed that architecture carried almost all of it: 72.7%, '
   '85.7% and 97.7% of variance, against 6.0%, 6.5% and 0.7% for the epithelial fraction (Table 3). '
   'Tumour identity contributed 4.4%, 1.6% and 0.6%, and the IFN-gamma programme 16.9%, 6.2% and 1.0%. '
   'In score units, shifting the non-epithelial pools from immune-hot to stroma-rich moved the score by '
   '1.01-2.24, equivalent to 2.03-2.41 within-cohort standard deviations, whereas the full epithelial '
   'fraction range moved it by 0.17-0.93 standard deviations and tumour identity by 0.30-0.51.')
bp('The direction was consistent across cohorts: immune-hot architecture gave the lowest score (0.042 in '
   'GSE169379, -1.89 in GSE135337) and stroma-rich the highest (1.05 and -1.33). Epithelial fraction acted '
   'in the opposite direction to a tumour-intrinsic signal: raising it lowered the score modestly, because '
   'diluting stroma and myeloid content lowers barrier programmes faster than any tumour programme raises '
   'them.')

h('3.4. Identifiability across platforms', size=11, space_before=8)
bp('Spike-in calibration recovered all three compartments accurately on held-out specimens (r 0.965, '
   '0.990 and 0.987; root mean square error 0.036, 0.026 and 0.029), and stromal share almost exactly '
   '(r 0.996, error 0.020). The epithelial estimate nevertheless had a resolution floor of 0.064.')
bp('That floor became decisive across platforms: all five harmonisation schemes failed on IMvigor210, '
   'where the estimated epithelial fraction had a median of 0.051 and an interquartile range of 0.000 - '
   'the same value for every specimen. The cause is scale, not modelling: the signature genes carry 5.5% '
   'of bulk counts but 14.1% of pseudo-bulk counts, a 2.5-fold difference in transcript abundance between '
   'platforms. Accuracy within a platform therefore does not establish validity across platforms, and we '
   'report no absolute fractions; all bulk analyses use relative shares (Section 2.7).')

h('3.5. The same structure in three bulk cohorts', size=11, space_before=8)
bp('In bulk tissue, composition was the largest block of the resistance score in every cohort: 0.376 of '
   'explained variance in IMvigor210, 0.401-0.424 in GSE176307 (official and local matrices) and 0.424 in '
   'TCGA-BLCA, against 0.145-0.203 for tumour state, 0.181-0.228 for IFN-gamma and 0.085 or less for '
   'clinical variables (Table 4; Figure 3). Coupling between stromal share and the score was rho = 0.718, '
   '0.784-0.816 and 0.760, and epithelial prominence was inversely related (rho = -0.21 to -0.33).')
bp('Masking the 21 overlapping marker genes left the recomputed score almost unchanged (rho 0.982-0.994 '
   'against the original score) and lowered the stromal coupling only from 0.718 to 0.694, from 0.784 to '
   '0.718 and from 0.760 to 0.730. The coupling is therefore not a definitional artefact of shared genes.')
bp('The two GSE176307 matrices also served as a reproducibility check: flattened concordance was 0.940 and '
   'per-gene median concordance 0.914, and every conclusion was unchanged between them.')

h('3.6. Composition does not explain benefit', size=11, space_before=8)
bp('For response, the ordering reversed. Composition contributed 0.019 of response variance in IMvigor210 '
   'and 0.025 in GSE176307, whereas clinical variables contributed 0.125 and 0.171 (Table 5; Figure 4). '
   'Tumour state and IFN-gamma contributed 0.048 and 0.018 in IMvigor210, and 0.018-0.020 and 0.015-0.020 '
   'in GSE176307. The full response models explained only 0.21-0.23 of variance, so most of the '
   'determinants of benefit lie outside these blocks.')
bp('Exploratory stratification by epithelial prominence tertiles gave response rates of 14.6%, 29.9% and '
   '24.5% in IMvigor210 (P = 0.032), but 17.2%, 14.3% and 23.3% (P = 0.66) in the local GSE176307 matrix '
   'and 17.2%, 10.7% and 26.7% (P = 0.29) in the official matrix, on 16 responses among 86 evaluable '
   'patients. With 16 events the analysis has little power; the result neither confirms nor refutes the '
   'pattern, but no threshold-based reading rule can be recommended. The score also carried no prognostic signal in GSE176307 (log-rank chi-square 2.42, '
   'P = 0.12).')

# ============ 讨论 ============
h('4. Discussion')
bp('The resistance score is usually described as a measure of tumour-cell immune escape. Our data say it '
   'is chiefly a measure of what else is in the specimen. When composition and tumour state were '
   'perturbed independently in three cohorts, composition carried 79-98% of the variance, and within '
   'composition the stromal:immune architecture carried almost all of it while the epithelial fraction '
   'carried little. The same ordering appeared observationally in three bulk cohorts, with composition the '
   'largest block (0.38-0.42) and coupling that survived removal of every shared marker gene.')
bp('This resolves an apparent paradox in the literature: pathway programmes correlate strongly with '
   'resistance phenotypes yet add little to sample-level prediction. If most between-sample variance in '
   'the score is composition, then a model that already contains a composition proxy has little left to '
   'gain, and a model that does not will attribute the composition effect to the programme. It also '
   'explains why such scores transfer poorly: the epithelial fraction varies from 0.06% to 97% in '
   'routinely collected tissue, and the score follows the stromal and myeloid content of the fragment '
   '[21] rather than the biology of the malignant cell.')
bp('Three practical consequences follow. First, a resistance score measured on a specimen of unknown '
   'composition is a tissue-phenotype index; comparisons between specimens are comparisons of '
   'composition unless composition is measured and reported. Second, tumour-intrinsic statements require '
   'specimens of sufficient purity, stated as a design constraint rather than a post-hoc correction. Third, the '
   'score should not be offered as a cross-cohort ICI biomarker: composition explained about 2% of '
   'response variance, clinical variables 12-17%, and the two were not interchangeable.')
bp('The identifiability result applies beyond this score. '
   'Deconvolution can be accurate within a platform (r of 0.96-0.99 here) and still be uninformative '
   'across platforms, because a signature that covers a small share of the transcriptome is dominated by '
   'platform scale. Reporting a fraction estimated from a 100-400 gene panel, without a same-platform '
   'spike-in, is therefore not interpretable as a purity estimate. Relative shares, which cancel the '
   'platform term, remain usable and are what we report.')
bp('Limitations should be weighed. Annotation was marker-based rather than cluster-based, which is weaker '
   'for transitional states. The GSE222315 object carries a 145-gene panel normalised within panel, so '
   'epithelial totals are partly cancelled and its epithelial share and effect size are underestimated; '
   'only direction is compared across cohorts. The conservative estimate of the composition share is '
   '64.3% (GSE169379 under ssGSEA rescoring). Absolute fractions remain unidentifiable without a spike-in '
   'generated on the same platform as the bulk cohort or an orthogonal histological measurement; neither '
   'was performed, and no wet-lab validation is reported. GSE176307 provides 88 specimens and 16 '
   'responses, which bounds the stratification analysis, and the design perturbs composition with real '
   'cells but not with real tissue architecture.')
bp('In summary, a widely used bulk ICI resistance score in bladder cancer is predominantly a readout of '
   'tissue composition, with stromal:immune architecture as its main axis. Treating it as a tumour-cell '
   'programme overstates what it measures; treating it as a specimen-level phenotype, with composition '
   'reported alongside, is what the data support. Its failure to transport across cohorts is then a '
   'consequence of what it reads.')

# ============ 声明 ============
h('Declarations')
p('Ethics approval: not required (secondary analysis of de-identified public data; see Section 2.1).', spacing=1.5)
p('Consent to participate: not applicable.', spacing=1.5)
p('Data availability: all datasets are public (GSE169379, GSE135337, GSE222315, GSE176307, TCGA-BLCA, '
  'IMvigor210 via EGAS00001002556). Derived tables and code: '
  'https://github.com/worldbmw/bladder-ici-response-prediction, archived on Zenodo '
  '(DOI: 10.5281/zenodo.25547533).', spacing=1.5)
p('Funding: none.', spacing=1.5)
p('Conflicts of interest: none declared.', spacing=1.5)
p('Author contributions: M.B. and L.G. designed the study; M.B. performed the analyses; Z.G. and Y.Z. '
  'curated the cohorts; Z.N. verified the statistical code; all authors wrote and approved the manuscript.',
  spacing=1.5)

# ============ 表 ============
doc.add_page_break()
h('Tables', space_before=0)

table(['Cohort', 'Accession', 'Assay', 'n', 'Role in this study'],
      [['GSE169379', 'GSE169379', 'snRNA-seq', '67,988 nuclei / 25 patients', 'Factorial design; primary cohort'],
       ['GSE135337', 'GSE135337', 'scRNA-seq', '40,346 cells / 8 samples', 'Factorial design; replication'],
       ['GSE222315', 'GSE222315', 'scRNA-seq (10x)', '102,232 cells / 13 samples', 'Factorial design; measured composition'],
       ['IMvigor210', 'EGAS00001002556', 'RNA-seq', '348', 'Bulk attribution; response (n = 234)'],
       ['GSE176307', 'GSE176307', 'RNA-seq (TPM)', '88 (86 evaluable)', 'Bulk attribution; response; matrix reproducibility'],
       ['TCGA-BLCA', 'TCGA-BLCA', 'RNA-seq', '408', 'Bulk attribution without ICI annotation']],
      [2.6, 3.4, 3.0, 3.8, 5.4],
      'Table 1. Cohorts used in this study.',
      note='Response was defined as complete or partial response; stable and progressive disease were '
           'classified as non-response. GSE222315 epithelial fractions ranged from 0.06% to 96.7%.')

table(['Cohort', 'Pseudo-bulk', 'Composition share, %', 'Tumour share, %', 'Ratio', 'R-squared',
       'ssGSEA share, %', 'ssGSEA ratio'],
      [['GSE169379', '1,440', '78.7', '21.3', '3.69', '0.998', '64.3', '1.80'],
       ['GSE135337', '1,440', '92.3', '7.7', '11.93', '0.995', '86.2', '6.24'],
       ['GSE222315', '1,800', '98.4', '1.6', '60.97', '0.997', '95.4', '20.83']],
      [2.8, 2.2, 3.4, 2.8, 1.8, 2.2, 2.8, 2.2],
      'Table 2. Variance of the resistance score attributable to composition and to the tumour axis.',
      note='Shares are exact Shapley values over the two-group partition; the ratio is composition share '
           'divided by tumour share. The ssGSEA columns rescore the composite with an ssGSEA '
           'implementation as a scoring sensitivity analysis. The pre-specified criterion (share of at '
           'least 0.50 and ratio of at least 1.5) was met in all three cohorts under both scorings.')

table(['Factor', 'GSE169379, %', 'GSE135337, %', 'GSE222315, %', 'Effect size, SD'],
      [['Stromal:immune architecture', '72.7', '85.7', '97.7', '2.03-2.41'],
       ['Epithelial fraction', '6.0', '6.5', '0.7', '0.10-0.59'],
       ['Tumour identity', '4.4', '1.6', '0.6', '0.16-0.51'],
       ['IFN-gamma programme', '16.9', '6.2', '1.0', '0.18-0.92'],
       ['Residual', '0.0', '0.0', '0.0', '-']],
      [5.0, 2.8, 2.8, 2.8, 3.2],
      'Table 3. Four-factor decomposition of the resistance score.',
      note='Values are Shapley shares of explained variance. Effect size is the span of the fitted score '
           'across factor levels divided by the within-cohort standard deviation; ranges are across the '
           'three cohorts.')

table(['Cohort', 'n', 'rho, stromal share', 'rho after masking', 'Composition', 'Tumour state',
       'IFN-gamma', 'Clinical', 'R-squared'],
      [['IMvigor210', '348', '0.718', '0.694', '0.376', '0.145', '0.212', '0.085', '0.817'],
       ['GSE176307 (local)', '88', '0.784', '0.718', '0.424', '0.180', '0.181', '0.011', '0.797'],
       ['GSE176307 (official)', '88', '0.816', '0.775', '0.401', '0.190', '0.228', '0.014', '0.832'],
       ['TCGA-BLCA', '408', '0.760', '0.730', '0.424', '0.203', '0.191', 'not available', '0.819']],
      [3.2, 1.2, 2.4, 2.4, 3.0, 2.0, 1.8, 2.2, 1.8],
      'Table 4. Observational attribution of the resistance score in bulk cohorts.',
      note='Composition and the three molecular blocks are exact Shapley values of explained variance; '
           'rho is the Spearman correlation between stromal share and the score, before and after removal '
           'of 21 marker genes shared with the programme sets.')

table(['Cohort', 'n with response', 'Composition', 'Tumour state', 'IFN-gamma', 'Clinical',
       'R-squared'],
      [['IMvigor210', '234', '0.019', '0.048', '0.018', '0.125', '0.210'],
       ['GSE176307 (local)', '86', '0.025', '0.018', '0.015', '0.171', '0.229'],
       ['GSE176307 (official)', '86', '0.025', '0.020', '0.020', '0.167', '0.232']],
      [3.4, 2.8, 2.4, 2.4, 2.2, 2.2, 2.0],
      'Table 5. Attribution of response to ICI in the two treated cohorts.',
      note='Values are Shapley shares of explained variance in a logistic model of response. Clinical '
           'variables were TMB and PD-L1 score in IMvigor210 and TMB in GSE176307.')

# ============ 图 ============
doc.add_page_break()
h('Figure legends', space_before=0)

figure('fig1_design_v3.png', 16.0,
       'Figure 1. Study design. (A) Three single-cell cohorts for the factorial design and three bulk '
       'cohorts for observational attribution. (B) Four factors perturbed independently, giving 144 '
       'conditions and 1,440 pseudo-bulk specimens per cohort (180 and 1,800 in GSE222315). '
       '(C) Spike-in calibration establishes within-platform accuracy and the resolution floor; five '
       'harmonisation schemes fail to recover absolute fractions across platforms. (D) Attribution in '
       'controlled and observational settings.')

figure('fig_three_cohort_factorial.png', 16.0,
       'Figure 2. Composition dominates the score in three independent cohorts. (A) Shapley shares of the '
       'composition and tumour axes (78.7%, 92.3% and 98.4% for composition). (B) Four-factor shares, '
       'with stromal:immune architecture dominant in every cohort. (C) Measured epithelial fractions of '
       'the 13 GSE222315 specimens (0.1-96.7%) against the designed grid.')

figure('fig_s5_observed_attribution.png', 16.0,
       'Figure 3. Observational attribution in IMvigor210. (A) Validation of the relative composition '
       'proxy against known composition in pseudo-bulk specimens. (B) Stromal share against the '
       'resistance score (rho = 0.718; 0.694 after masking). (C) Four-block Shapley decomposition of the '
       'score and of response. (D) Response rate by epithelial-prominence tertile, shown as the '
       'exploratory analysis that did not replicate.')

figure('fig_s7_external_validation.png', 16.0,
       'Figure 4. Replication and its boundary in independent bulk cohorts. (A) Score-composition '
       'coupling in three cohorts before and after masking. (B) Four-block attribution. (C) Response '
       'attribution: composition against clinical variables. (D) Response rate by epithelial-prominence '
       'tertile in GSE176307, where the pattern seen in IMvigor210 was not reproduced.')

# ============ 参考文献 ============
doc.add_page_break()
h('References', space_before=0)
REFS = [
    'Sung H, Ferlay J, Siegel RL, Laversanne M, Soerjomataram I, Jemal A, et al. Global cancer '
    'statistics 2020: GLOBOCAN estimates of incidence and mortality worldwide for 36 cancers in 185 '
    'countries. CA Cancer J Clin. 2021;71:209-249.',
    'Rosenberg JE, Hoffman-Censits J, Powles T, van der Heijden MS, Balar AV, Necchi A, et al. '
    'Atezolizumab in patients with locally advanced and metastatic urothelial carcinoma who have '
    'progressed following treatment with platinum-based chemotherapy: a single-arm, multicentre, phase 2 '
    'trial. Lancet. 2016;387:1909-1920.',
    'Balar AV, Galsky MD, Rosenberg JE, Powles T, Petrylak DP, Bellmunt J, et al. Atezolizumab as '
    'first-line treatment in cisplatin-ineligible patients with locally advanced and metastatic urothelial '
    'carcinoma: a single-arm, multicentre, phase 2 trial. Lancet. 2017;389:67-76.',
    'Powles T, Park SH, Voog E, Caserta C, Valderrama BP, Gurney H, et al. Avelumab maintenance therapy '
    'for advanced or metastatic urothelial carcinoma. N Engl J Med. 2020;383:1218-1230.',
    'Galsky MD, Arija JAA, Bamias A, Davis ID, De Santis M, Kikuchi E, et al. Atezolizumab with or '
    'without chemotherapy in metastatic urothelial cancer (IMvigor130): a multicentre, randomised, '
    'placebo-controlled phase 3 trial. Lancet. 2020;395:1547-1557.',
    'Samstein RM, Lee CH, Shoushtari AN, Hellmann MD, Shen R, Janjigian YY, et al. Tumor mutational load '
    'predicts survival after immunotherapy across multiple cancer types. Nat Genet. 2019;51:202-206.',
    'Cristescu R, Mogg R, Ayers M, Albright A, Murphy E, Yearley J, et al. Pan-tumor genomic biomarkers '
    'for PD-1 checkpoint blockade-based immunotherapy. Science. 2018;362:eaar3593.',
    'Ayers M, Lunceford J, Nebozhyn M, Murphy E, Loboda A, Kaufman DR, et al. IFN-gamma-related mRNA '
    'profile predicts clinical response to PD-1 blockade. J Clin Invest. 2017;127:2930-2940.',
    'Jiang P, Gu S, Pan D, Fu J, Sahu A, Hu X, et al. Signatures of T cell dysfunction and exclusion '
    'predict cancer immunotherapy response. Nat Med. 2018;24:1550-1558.',
    'Auslander N, Zhang G, Lee JS, Frederick DT, Miao B, Moll T, et al. Robust prediction of response to '
    'immune checkpoint blockade therapy in metastatic melanoma. Nat Med. 2018;24:1542-1549.',
    'Aran D, Sirota M, Butte AJ. Systematic pan-cancer analysis of tumour purity. Nat Commun. 2015;6:8971.',
    'Yoshihara K, Shahmoradgoli M, Martinez E, Vegesna R, Kim H, Torres-Garcia W, et al. Inferring tumour '
    'purity and stromal and immune cell admixture from expression data. Nat Commun. 2013;4:2612.',
    'Newman AM, Liu CL, Green MR, Gentles AJ, Feng W, Xu Y, et al. Robust enumeration of cell subsets from '
    'tissue expression profiles. Nat Methods. 2015;12:453-457.',
    'Subramanian A, Tamayo P, Mootha VK, Mukherjee S, Ebert BL, Gillette MA, et al. Gene set enrichment '
    'analysis: a knowledge-based approach for interpreting genome-wide expression profiles. Proc Natl Acad '
    'Sci USA. 2005;102:15545-15550.',
    'Barbie DA, Tamayo P, Boehm JS, Kim SY, Moody SE, Dunn IF, et al. Systematic RNA interference reveals '
    'that oncogenic KRAS-driven cancers require TBK1. Nature. 2009;462:108-112.',
    'Hanzelmann S, Castelo R, Guinney J. GSVA: gene set variation analysis for microarray and RNA-seq '
    'data. BMC Bioinformatics. 2013;14:7.',
    'Johnson WE, Li C, Rabinovic A. Adjusting batch effects in microarray expression data using empirical '
    'Bayes methods. Biostatistics. 2007;8:118-127.',
    'Thorsson V, Gibbs DL, Brown SD, Wolf D, Bortone DS, Ou Yang TH, et al. The immune landscape of '
    'cancer. Immunity. 2018;48:812-830.',
    'Cancer Genome Atlas Research Network. Comprehensive molecular characterization of urothelial bladder '
    'carcinoma. Nature. 2014;507:315-322.',
    'Shapley LS. A value for n-person games. In: Kuhn HW, Tucker AW, editors. Contributions to the Theory '
    'of Games II. Princeton: Princeton University Press; 1953. p. 307-317.',
    'Mariathasan S, Turley SJ, Nickles D, Castiglioni A, Yuen K, Wang Y, et al. TGF-beta attenuates tumour '
    'response to PD-L1 blockade by contributing to exclusion of T cells. Nature. 2018;554:544-548.',
]
for i, ref in enumerate(REFS, 1):
    par = doc.add_paragraph()
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.left_indent = Cm(0.6)
    par.paragraph_format.first_line_indent = Cm(-0.6)
    par.paragraph_format.space_after = Pt(4)
    r = par.add_run(f'{i}. {ref}')
    r.font.size = Pt(10.5)

body_words = sum(len(re.findall(r"[A-Za-z0-9%.:/=+-]+", t)) for t in BODY)
abs_words = sum(len(re.findall(r"[A-Za-z0-9%.:/=+-]+", t)) for _, t in ABSTRACT)
main_words = body_words - abs_words
for par in doc.paragraphs:
    if par.text.startswith('Word count:'):
        new = (f'Word count: abstract {abs_words}; main text {main_words}; 5 tables; '
               f'4 figures; {len(REFS)} references')
        for r in list(par.runs):
            r._element.getparent().remove(r._element)
        rr = par.add_run(new)
        rr.font.size = Pt(11)
doc.save(DOC)
print('saved', DOC)
print('abstract words', abs_words)
print('main text words', main_words)



