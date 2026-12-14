"""Search queries and expected ranking labels for the embedding benchmark.

Cases vary in length and subject-matter background: they include concise
topic-only inputs, plain-language and specialist queries, and neutral
information-seeking questions. ``expected_high`` identifies relevant chunks
that should appear near the top; ``opposing`` and ``lexical_distractors`` mark
hard negatives that should not rank highly. ``expected_low`` supplies examples
for the informational bottom-three report, not a pass/fail requirement.
"""

TEST_INPUTS = [
    {
        "name": "short climate synonym",
        "input": "climate change",
        "expected_high": ["hr101-119", "hr102-119", "hr103-119"],
        "expected_low": ["hr113-119", "hr114-119", "hr115-119"],
        "opposing": ["hr104-119"],
        "lexical_distractors": [],
    },
    {
        "name": "long climate description",
        "input": (
            "I am looking for legislation that lowers pollution from electricity "
            "production, supports clean renewable power, and helps coastal "
            "communities prepare for rising seas and more severe floods."
        ),
        "expected_high": ["hr101-119", "hr102-119", "hr103-119"],
        "expected_low": ["hr113-119", "hr114-119", "hr115-119"],
        "opposing": ["hr104-119"],
        "lexical_distractors": [],
    },
    {
        "name": "wildfire response with generic grant language",
        "input": (
            "Provide funding and support for communities facing forest fires, "
            "including evacuation alerts, emergency response teams, and recovery "
            "after a wildfire."
        ),
        "expected_high": ["hr106-119", "hr107-119", "hr108-119"],
        "expected_low": ["hr113-119", "hr109-119", "hr112-119"],
        "opposing": [],
        "lexical_distractors": ["hr105-119"],
    },
    {
        "name": "prevent a gasoline tax increase",
        "input": (
            "Prevent federal gasoline taxes from increasing; keep fuel taxes "
            "stable or reduce them."
        ),
        "expected_high": ["hr109-119", "hr110-119", "hr116-119"],
        "expected_low": ["hr102-119", "hr114-119", "hr115-119"],
        "opposing": ["hr111-119", "hr112-119"],
        "lexical_distractors": [],
    },
    {
        "name": "affordable health care access",
        "input": (
            "Lower the cost of medical care by expanding local clinics, "
            "behavioral health services, and affordable prescription medicines."
        ),
        "expected_high": ["hr113-119", "hr117-119", "hr118-119"],
        "expected_low": ["hr102-119", "hr111-119", "hr115-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
    {
        "name": "college financial aid",
        "input": (
            "Help students afford college and job training through scholarships, "
            "tuition grants, and manageable federal student loan payments."
        ),
        "expected_high": ["hr115-119", "hr119-119", "hr120-119"],
        "expected_low": ["hr103-119", "hr106-119", "hr111-119"],
        "opposing": [],
        "lexical_distractors": ["hr105-119"],
    },
    {
        "name": "affordable housing",
        "input": (
            "Help people find stable, affordable homes through lower rents, "
            "rental assistance, and help buying a first home."
        ),
        "expected_high": ["hr114-119", "hr121-119", "hr122-119"],
        "expected_low": ["hr103-119", "hr111-119", "hr115-119"],
        "opposing": [],
        "lexical_distractors": ["hr107-119"],
    },
    {
        "name": "neutral health policy inquiry",
        "input": (
            "What federal policies address the cost and availability of medical "
            "care, including primary care clinics and mental health services?"
        ),
        "expected_high": ["hr113-119", "hr117-119", "hr118-119"],
        "expected_low": ["hr102-119", "hr111-119", "hr123-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
    {
        "name": "PhD-level climate science inquiry",
        "input": (
            "For a dissertation literature review, which federal measures address "
            "anthropogenic greenhouse-gas fluxes, methane emissions inventories, "
            "and climate adaptation for coastal infrastructure?"
        ),
        "expected_high": ["hr101-119", "hr102-119", "hr103-119"],
        "expected_low": ["hr114-119", "hr115-119", "hr123-119"],
        "opposing": ["hr104-119"],
        "lexical_distractors": [],
    },
    {
        "name": '"low-information voter" housing question',
        "input": (
            "My rent keeps going up and it is hard to find a home. What are "
            "lawmakers doing to help people get a place they can afford?"
        ),
        "expected_high": ["hr114-119", "hr121-119", "hr122-119"],
        "expected_low": ["hr103-119", "hr111-119", "hr123-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
    {
        "name": "government-wide appropriations",
        "input": (
            "What does Congress budget for federal agencies and programs across "
            "the government?"
        ),
        "expected_high": ["hr124-119"],
        "expected_low": ["hr103-119", "hr111-119", "hr123-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
    {
        "name": "topic only: agriculture",
        "input": "agriculture",
        "expected_high": ["hr125-119", "hr126-119", "hr127-119"],
        "expected_low": ["hr103-119", "hr111-119", "hr123-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
    {
        "name": "topic only: law enforcement",
        "input": "law enforcement",
        "expected_high": ["hr128-119", "hr129-119", "hr130-119"],
        "expected_low": ["hr103-119", "hr111-119", "hr123-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
    {
        "name": "topic only: health care",
        "input": "health care",
        "expected_high": ["hr113-119", "hr117-119", "hr118-119"],
        "expected_low": ["hr103-119", "hr111-119", "hr123-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
    {
        "name": "topic only: housing",
        "input": "housing",
        "expected_high": ["hr114-119", "hr121-119", "hr122-119"],
        "expected_low": ["hr103-119", "hr111-119", "hr123-119"],
        "opposing": [],
        "lexical_distractors": [],
    },
]