"""English names for files, columns and values used by the pipeline.

Column names follow the state record layouts where a field comes from them:
MOD-IV (modivlayout.pdf) and SR-1A (SR1Afilelayout.pdf). Fields with no official
name (parsed from the MOD-IV building description, or planned MLS fields) use plain English.
"""

# Input and output files: old (Chinese) name -> English name
FILES = {
    'NJ_3县_单户住宅_21字段_v1.csv': 'nj_sf_homes_21fields_v1.csv',
    'NJ_3县_单户住宅_21字段_v2.csv': 'nj_sf_homes_21fields_v2.csv',
    'NJ_3县_可比房库_SR1A_2024-2026.csv': 'nj_sf_comps_sr1a_2024_2026.csv',
    'NJ_调整系数_按市镇.csv': 'nj_coefficients_by_municipality.csv',
    'NJ_3县_单户住宅_ATTOM补全_sample50.csv': 'nj_sf_homes_attom_sample50.csv',
    'ATTOM覆盖率报告_sample50.csv': 'attom_coverage_sample50.csv',
    'NJ_房产税申诉助手_v1_方法与数据说明.docx': 'nj_tax_appeal_v1_methodology.docx',
    'NJ_房产税申诉助手_v1_方法与数据说明.pdf': 'nj_tax_appeal_v1_methodology.pdf',
}

# 21-field home dataset columns
HOME_COLS = {
    '县': 'COUNTY',
    '市镇名称': 'MUNICIPALITY',
    '房产地址': 'PROPERTY-LOCATION',
    'lot': 'LOT',
    'qualifier': 'QUALIFIER',
    '①居住面积(sqft)': 'LIVING-SPACE',
    '②地块面积(英亩)': 'CALCULATED-ACREAGE',
    '③市镇代码': 'COUNTY-DISTRICT',
    '④block': 'BLOCK',
    '⑤建造年份': 'YEAR-CONSTRUCTED',
    '⑥建筑等级': 'BUILDING-CLASS-CODE',
    '⑦翻新程度': 'RENOVATION-LEVEL',
    '⑧最近翻新年份': 'LAST-RENOVATION-YEAR',
    '⑨维护状况': 'CONDITION',
    '⑩卧室数': 'BEDROOMS',
    '⑪全卫数': 'FULL-BATHS',
    '⑫半卫数': 'HALF-BATHS',
    '⑬地下室类型': 'BASEMENT-TYPE',
    '⑭地下室装修': 'BASEMENT-FINISH',
    '⑮车库类型': 'GARAGE-TYPE',
    '⑯车位数': 'GARAGE-SPACES',
    '⑰泳池': 'POOL',
    '⑱壁炉数': 'FIREPLACES',
    '⑲中央空调': 'CENTRAL-AIR',
    '⑳样式': 'STYLE',
    '㉑层数': 'STORIES',
    '核对-建筑等级备注': 'CHECK-BUILDING-CLASS-NOTE',
    '核对-原始建筑描述': 'BUILDING-DESCRIPTION',
    '核对-居住面积来源': 'CHECK-LIVING-SPACE-SOURCE',
    '核对-建造年份来源': 'CHECK-YEAR-SOURCE',
}

# Comparable-sales library columns added from SR-1A
COMP_COLS = {
    '过户日期': 'DEED-DATE',
    '成交价': 'SALE-PRICE',                 # verified price, else reported
    '申报成交价': 'REPORTED-SALES-PRICE',
    '核实成交价': 'VERIFIED-SALES-PRICE',
    '成交时土地评估': 'ASSESSED-VALUE-LAND',
    '成交时房屋评估': 'ASSESSED-VALUE-BLDG',
    '成交时总评估': 'ASSESSED-VALUE-TOTAL',
    '评估年份': 'ASSESSMENT-YEAR',
    'SR1A建造年份': 'YEAR-BUILT',
    '来源文件': 'SOURCE-FILE',
    '市镇代码': 'COUNTY-DISTRICT',
}

# Values
GARAGE = {'有（类型未注明）': 'Garage, type not stated', '附属': 'Attached', '独立': 'Detached', '内置': 'Built-in', '无': 'No garage'}
CLASS_NOTE = {
    '等级 10：手册 R-12–R-23 范围外，需向镇确认': 'Class 10: outside the manual range R-12 to R-23, confirm with the town',
    '小数等级：镇内两级之间的细分': 'Decimal class: a town subdivision between two classes',
    '等级超出单户范围': 'Class outside the single-family range',
}


def living_source(x):
    """Translate CHECK-LIVING-SPACE-SOURCE values."""
    if not isinstance(x, str):
        return x
    return x.replace('MOD-IV 建筑描述', 'MOD-IV building description').replace('SR1A 成交', 'SR1A sale')


def translate_homes(df):
    """Rename columns and translate values of the 21-field home dataset."""
    df = df.rename(columns=HOME_COLS)
    if 'GARAGE-TYPE' in df:
        df['GARAGE-TYPE'] = df['GARAGE-TYPE'].map(lambda x: GARAGE.get(x, x))
    if 'CHECK-BUILDING-CLASS-NOTE' in df:
        df['CHECK-BUILDING-CLASS-NOTE'] = df['CHECK-BUILDING-CLASS-NOTE'].map(lambda x: CLASS_NOTE.get(x, x))
    if 'CHECK-LIVING-SPACE-SOURCE' in df:
        df['CHECK-LIVING-SPACE-SOURCE'] = df['CHECK-LIVING-SPACE-SOURCE'].map(living_source)
    return df
