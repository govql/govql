"""Mock bill records for realistic semantic-search ranking checks.

Records use the database-facing bill and summary fields and are passed through
the production ``bill_chunks`` formatter, so each fixture has the same
title/policy/summary context as a persisted embedding. The corpus spans
environment, healthcare, education, housing, agriculture, law enforcement,
taxation, and public finance. It includes close topical contrasts, an unrelated
commemorative-stamp bill, and a broad appropriations bill to expose both
false-positive matches and the ambiguity of very general legislation.
"""

from bill_content import bill_chunks

UNRELATED_BILL_IDS = {"hr123-119"}
BROAD_BILL_IDS = {"hr124-119"}

MOCK_BILLS = [
    {
        "bill_id": "hr101-119",
        "title": "Community Solar Access Act",
        "policy_area": "Energy",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Replaces coal-fired power with rooftop solar and wind "
                    "generation, funding grid connections and battery storage "
                    "to reduce carbon emissions from electricity."
                ),
            }
        ],
    },
    {
        "bill_id": "hr102-119",
        "title": "Coastal Resilience and Wetlands Restoration Act",
        "policy_area": "Environmental Protection",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Restores coastal wetlands and strengthens flood barriers to "
                    "protect communities from rising seas, storm surges, and "
                    "increasingly severe flooding."
                ),
            }
        ],
    },
    {
        "bill_id": "hr103-119",
        "title": "Greenhouse Gas Monitoring Act",
        "policy_area": "Science, Technology, Communications",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Requires measurement and public reporting of carbon dioxide "
                    "and methane pollution from major industrial facilities, "
                    "including inventories of emissions reductions."
                ),
            }
        ],
    },
    {
        "bill_id": "hr104-119",
        "title": "Domestic Oil and Gas Production Act",
        "policy_area": "Energy",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Expands federal leases for oil and gas extraction, streamlines "
                    "drilling permits, and removes limits on fossil fuel production "
                    "on public lands."
                ),
            }
        ],
    },
    {
        "bill_id": "hr105-119",
        "title": "Public Library Community Grants Act",
        "policy_area": "Education",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Provides funding and support to local communities for public "
                    "library books, digital services, and programs that help people "
                    "access educational resources."
                ),
            }
        ],
    },
    {
        "bill_id": "hr106-119",
        "title": "Wildfire Evacuation and Emergency Response Act",
        "policy_area": "Emergency Management",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Coordinates forest-fire detection, evacuation alerts, and "
                    "emergency response teams to protect residents during wildfires."
                ),
            }
        ],
    },
    {
        "bill_id": "hr107-119",
        "title": "Wildfire Recovery and Rebuilding Act",
        "policy_area": "Emergency Management",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Provides temporary housing and rebuilding assistance to "
                    "families whose homes were destroyed by forest fires."
                ),
            }
        ],
    },
    {
        "bill_id": "hr108-119",
        "title": "Forest Fire Prevention Act",
        "policy_area": "Forests, Forestry",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Reduces dangerous forest fuels through controlled burns, "
                    "vegetation management, and firebreaks that prevent large "
                    "wildfires."
                ),
            }
        ],
    },
    {
        "bill_id": "hr109-119",
        "title": "Federal Motor Fuel Tax Freeze Act",
        "policy_area": "Taxation",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Keeps federal gasoline and diesel tax rates unchanged and "
                    "prevents an increase in the tax paid by drivers at the pump."
                ),
            }
        ],
    },
    {
        "bill_id": "hr110-119",
        "title": "Motor Fuel Tax Relief Act",
        "policy_area": "Taxation",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Reduces federal taxes on gasoline and diesel purchases to "
                    "lower the cost of fuel for consumers and commercial drivers."
                ),
            }
        ],
    },
    {
        "bill_id": "hr111-119",
        "title": "Federal Gasoline Tax Increase Act",
        "policy_area": "Taxation",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Raises the federal gasoline tax and increases the amount "
                    "drivers pay for each gallon of fuel."
                ),
            }
        ],
    },
    {
        "bill_id": "hr112-119",
        "title": "Annual Motor Fuel Tax Adjustment Act",
        "policy_area": "Taxation",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Indexes federal taxes on gasoline and diesel to inflation, "
                    "increasing fuel taxes each year for motorists."
                ),
            }
        ],
    },
    {
        "bill_id": "hr113-119",
        "title": "Prescription Drug Affordability Act",
        "policy_area": "Health",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Allows Medicare to negotiate prescription medicine prices "
                    "and limits out-of-pocket costs for patients."
                ),
            }
        ],
    },
    {
        "bill_id": "hr114-119",
        "title": "Veterans Housing Assistance Act",
        "policy_area": "Housing",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Provides rental assistance, temporary shelter, and home "
                    "loans to veterans experiencing housing insecurity."
                ),
            }
        ],
    },
    {
        "bill_id": "hr115-119",
        "title": "Student Scholarship Support Act",
        "policy_area": "Education",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Funds scholarships and grants to support students attending "
                    "colleges and vocational training programs."
                ),
            }
        ],
    },
    {
        "bill_id": "hr116-119",
        "title": "Commuter Fuel Tax Credit Act",
        "policy_area": "Taxation",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Creates a refundable credit for gasoline and diesel taxes "
                    "paid by commuters, reducing their federal fuel tax burden."
                ),
            }
        ],
    },
    {
        "bill_id": "hr117-119",
        "title": "Rural Community Health Clinic Access Act",
        "policy_area": "Health",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Funds community health centers in rural and medically "
                    "underserved areas, expanding primary care, preventive "
                    "services, and clinician staffing."
                ),
            }
        ],
    },
    {
        "bill_id": "hr118-119",
        "title": "Mental Health Crisis Services Act",
        "policy_area": "Health",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Creates community behavioral health clinics and funds "
                    "counseling, psychiatric care, and crisis response for patients."
                ),
            }
        ],
    },
    {
        "bill_id": "hr119-119",
        "title": "College Scholarship and Tuition Grant Act",
        "policy_area": "Education",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Expands need-based grants and scholarships to help "
                    "undergraduate students pay college tuition and vocational "
                    "training costs."
                ),
            }
        ],
    },
    {
        "bill_id": "hr120-119",
        "title": "Student Loan Payment Relief Act",
        "policy_area": "Education",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Lowers monthly payments on federal student loans, offers "
                    "income-based repayment, and forgives balances for public "
                    "service workers."
                ),
            }
        ],
    },
    {
        "bill_id": "hr121-119",
        "title": "Affordable Rental Housing Act",
        "policy_area": "Housing",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Funds construction and preservation of affordable rental "
                    "apartments and provides rent assistance to low-income "
                    "households."
                ),
            }
        ],
    },
    {
        "bill_id": "hr122-119",
        "title": "First-Time Homebuyer Assistance Act",
        "policy_area": "Housing",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Offers down-payment assistance, mortgage credits, and "
                    "affordable home loans to first-time buyers seeking stable "
                    "housing."
                ),
            }
        ],
    },
    {
        "bill_id": "hr123-119",
        "title": "National Quilt Heritage Commemorative Stamp Act",
        "policy_area": "Arts, Culture, Religion",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Directs the Postal Service to issue a commemorative stamp "
                    "honoring historic American quilt patterns and their place in "
                    "the nation's decorative arts."
                ),
            }
        ],
    },
    {
        "bill_id": "hr124-119",
        "title": "Consolidated Federal Operations Appropriations Act",
        "policy_area": "Economics and Public Finance",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Provides annual budget authority for federal departments and "
                    "agencies, allocates amounts among government accounts, and "
                    "sets general rules for the obligation, transfer, and "
                    "availability of appropriated funds."
                ),
            }
        ],
    },
    {
        "bill_id": "hr125-119",
        "title": "Farm Market Access Act",
        "policy_area": "Agriculture and Food",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Supports family farms and agricultural producers through "
                    "market access programs, cooperative marketing, and technical "
                    "assistance for crop and livestock operations."
                ),
            }
        ],
    },
    {
        "bill_id": "hr126-119",
        "title": "Federal Crop Insurance Modernization Act",
        "policy_area": "Agriculture and Food",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Updates federal crop insurance for farmers, covering losses "
                    "to crops and livestock and improving risk protection for "
                    "agricultural producers."
                ),
            }
        ],
    },
    {
        "bill_id": "hr127-119",
        "title": "Agricultural Research and Extension Act",
        "policy_area": "Agriculture and Food",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Funds agricultural research into crop yields, plant diseases, "
                    "livestock health, and extension services that share findings "
                    "with farmers."
                ),
            }
        ],
    },
    {
        "bill_id": "hr128-119",
        "title": "Local Law Enforcement Support Act",
        "policy_area": "Crime and Law Enforcement",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Provides federal grants to local police departments for "
                    "officer training, investigative tools, and community safety "
                    "programs."
                ),
            }
        ],
    },
    {
        "bill_id": "hr129-119",
        "title": "Law Enforcement Training and Accountability Act",
        "policy_area": "Crime and Law Enforcement",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Establishes standards for police training, use-of-force "
                    "reporting, de-escalation, and independent review of "
                    "complaints against officers."
                ),
            }
        ],
    },
    {
        "bill_id": "hr130-119",
        "title": "Federal Criminal Investigation Resources Act",
        "policy_area": "Crime and Law Enforcement",
        "summaries": [
            {
                "action_desc": "Introduced",
                "summary_text": (
                    "Adds investigators and forensic resources for federal "
                    "criminal cases and supports coordination among law "
                    "enforcement agencies."
                ),
            }
        ],
    },
]

BILL_CHUNKS = [
    {
        "bill_id": bill["bill_id"],
        "chunk_number": chunk_number,
        "content": content,
    }
    for bill in MOCK_BILLS
    for chunk_number, content in enumerate(bill_chunks(bill))
]