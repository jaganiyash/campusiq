"""Generate Part C artifacts: 25 Private Indian Universities AI-Readiness Ranking.

Produces:
- research/university_rankings.csv
- research/university_rankings.xlsx (with live weighted formulas + rubric sheet)
- research/university_research.md
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RESEARCH_DIR = Path(__file__).resolve().parent

# Weights strictly sum to 1.00 (100%)
WEIGHTS = {
    "ai_programs": 0.25,
    "research_innovation": 0.20,
    "digital_infra": 0.20,
    "scale_footprint": 0.15,
    "tech_adoption": 0.10,
    "ai_demand": 0.10,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9

# 25 real private / deemed / non-profit private universities in India
# Scores are 1-10 rubric assessments based on publicly available evidence ONLY.
# Missing uniform student headcount figures are explicitly noted rather than invented.
UNIVERSITIES = [
    {
        "name": "VIT (Vellore Institute of Technology)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Vellore, Tamil Nadu",
        "website": "https://vit.ac.in",
        "ai_prog_evidence": "Dedicated B.Tech tracks in AI & Data Science, AI & ML, and Data Science.",
        "infra_evidence": "Large multi-campus computing labs, cloud/AI alliances (Microsoft, AWS), digital FFCS system.",
        "research_evidence": "High NIRF engineering standing (top private bracket), active research centers & patent output.",
        "scale_note": "Very large multi-campus student base (exact current total not uniformly audited here).",
        "scores": (9.5, 8.5, 9.0, 9.5, 9.0, 9.5),
        "sources": "https://vit.ac.in | https://www.nirfindia.org",
        "explanation": "Combines dedicated AI/DS programs with massive student scale and high digital-system maturity, creating strong demand for private campus AI.",
    },
    {
        "name": "BITS Pilani (Pilani, Goa, Hyderabad)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Pilani, Rajasthan",
        "website": "https://www.bits-pilani.ac.in",
        "ai_prog_evidence": "Rigorous CSE core with extensive AI/ML electives, dual-degree options, and digital programs.",
        "infra_evidence": "Modern computing labs across 3 Indian campuses and strong campus network infrastructure.",
        "research_evidence": "Consistently top-ranked private engineering research institute; strong AI/systems faculty output.",
        "scale_note": "Large multi-campus footprint across Pilani, Goa, and Hyderabad.",
        "scores": (9.0, 9.5, 9.0, 8.5, 9.0, 9.0),
        "sources": "https://www.bits-pilani.ac.in | https://www.nirfindia.org",
        "explanation": "Top-tier academic rigor, multi-campus governance complexity, and active Practice School industry linkages make it an ideal flagship AI campus.",
    },
    {
        "name": "IIIT Hyderabad (Autonomous Non-Profit)",
        "type": "Deemed-to-be University (N-PPP Non-Profit)",
        "city_state": "Hyderabad, Telangana",
        "website": "https://www.iiit.ac.in",
        "ai_prog_evidence": "Independent Department of AI with dedicated B.Tech, M.Tech, and Ph.D. programs.",
        "infra_evidence": "Specialized GPU/vision/robotics compute clusters and research-grade lab setups.",
        "research_evidence": "CVIT, Robotics Research Centre, Data Sciences Analytics Center; publishes at CVPR/NeurIPS/ACL.",
        "scale_note": "Focused research-intensive student population (smaller scale than mass private universities).",
        "scores": (10.0, 10.0, 9.5, 5.5, 9.0, 8.5),
        "sources": "https://www.iiit.ac.in",
        "explanation": "India's benchmark private non-profit AI research hub; lower raw scale than VIT/SRM but unmatched depth for local/research AI pilots.",
    },
    {
        "name": "SRM Institute of Science and Technology",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Kattankulathur, Tamil Nadu",
        "website": "https://www.srmist.edu.in",
        "ai_prog_evidence": "Dedicated B.Tech in Artificial Intelligence and Data Science with flexi-credit electives.",
        "infra_evidence": "Large specialized computing labs, modern campus IT systems, and industry tech partnerships.",
        "research_evidence": "Consistently ranked in NIRF top 20–30 engineering bracket with dedicated research wings.",
        "scale_note": "Very large multi-campus engineering & multi-disciplinary intake.",
        "scores": (9.0, 8.0, 8.5, 9.5, 8.5, 9.0),
        "sources": "https://www.srmist.edu.in | https://www.nirfindia.org",
        "explanation": "High student volume, specialized AI/DS degrees, and complex multi-department operations create compelling ROI for on-device assistants.",
    },
    {
        "name": "Manipal Academy of Higher Education (MIT Manipal)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Manipal, Karnataka",
        "website": "https://manipal.edu",
        "ai_prog_evidence": "B.Tech CSE with AI/ML and Data Science specializations; strong hackathon & coding culture.",
        "infra_evidence": "Established smart-campus digital stack and modern computing labs at MIT Manipal.",
        "research_evidence": "Strong NIRF University & Engineering rankings; active international exchange & research grants.",
        "scale_note": "Large multidisciplinary residential campus network.",
        "scores": (9.0, 8.5, 8.5, 8.5, 9.0, 8.5),
        "sources": "https://manipal.edu | https://www.nirfindia.org",
        "explanation": "Strong global pathways, high digital adoption, and thriving student tech culture position MAHE well for governed AI campus solutions.",
    },
    {
        "name": "Amrita Vishwa Vidyapeetham",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Coimbatore, Tamil Nadu",
        "website": "https://www.amrita.edu",
        "ai_prog_evidence": "Specialized B.Tech and M.Tech degrees in AI, Data Science, and Computational Engineering.",
        "infra_evidence": "Multi-campus computing & cybersecurity labs and digital research infrastructure.",
        "research_evidence": "Amrita Center for Cyber Security Systems and Networks, data science labs, strong research output.",
        "scale_note": "Large multi-campus footprint across South & North India.",
        "scores": (9.0, 9.0, 8.5, 8.5, 8.0, 8.5),
        "sources": "https://www.amrita.edu",
        "explanation": "Research-heavy multi-campus university with strong cybersecurity sensitivity — making private on-device AI especially relevant.",
    },
    {
        "name": "Bennett University",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Greater Noida, Uttar Pradesh",
        "website": "https://www.bennett.edu.in",
        "ai_prog_evidence": "CSE/AI programs covering deep learning, data analytics, and emerging Agentic AI modules.",
        "infra_evidence": "Bennett-NVIDIA CoE for AI with NVIDIA DGX-1 V100 GPU system; AWS Academy links.",
        "research_evidence": "Spearheads Leadingindia.ai deep-learning skilling/research initiative with AICTE.",
        "scale_note": "Growing residential private campus (exact current total not verified in this table).",
        "scores": (9.0, 8.5, 9.0, 7.0, 9.0, 8.5),
        "sources": "https://www.bennett.edu.in | https://indiaai.gov.in",
        "explanation": "Standout GPU compute readiness (NVIDIA CoE) and national AI skilling leadership make it a strong partner for local SLM labs.",
    },
    {
        "name": "Thapar Institute of Engineering & Technology",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Patiala, Punjab",
        "website": "https://www.thapar.edu",
        "ai_prog_evidence": "Dedicated CSE programs and departments focused on AI, ML, and Data Engineering.",
        "infra_evidence": "Modernized engineering labs and campus computing infrastructure.",
        "research_evidence": "Established research-intensive engineering institute with specialized AI/ML labs.",
        "scale_note": "Large residential engineering campus.",
        "scores": (8.5, 8.5, 8.0, 7.5, 8.5, 8.0),
        "sources": "https://www.thapar.edu",
        "explanation": "Balanced engineering rigor, active industry partnerships, and strong demand for curriculum-grounded student assistance.",
    },
    {
        "name": "Shiv Nadar Institution of Eminence",
        "type": "Deemed-to-be University (IoE; orig. State Private)",
        "city_state": "Greater Noida, Uttar Pradesh",
        "website": "https://snu.edu.in",
        "ai_prog_evidence": "Multidisciplinary B.Tech CSE/AI focusing on foundational math, deep learning, and data analytics.",
        "infra_evidence": "Research-grade campus computing infrastructure and high faculty-student mentorship.",
        "research_evidence": "Recognized research-intensive university model with growing NIRF engineering standing.",
        "scale_note": "Medium-sized selective residential research campus.",
        "scores": (8.5, 9.0, 8.5, 6.5, 8.5, 8.0),
        "sources": "https://snu.edu.in",
        "explanation": "Strong research ethos and emphasis on data ethics and academic rigor align naturally with transparent, citation-backed local AI.",
    },
    {
        "name": "Amity University",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Noida, Uttar Pradesh",
        "website": "https://www.amity.edu",
        "ai_prog_evidence": "Structured B.Tech programs in Artificial Intelligence, Data Science, and Machine Learning.",
        "infra_evidence": "Large tech-enabled campuses, high-tech labs, and centralized digital learning portals.",
        "research_evidence": "Active corporate resource center, patent filings, and multi-disciplinary research schools.",
        "scale_note": "Very large multi-campus private university network.",
        "scores": (8.0, 7.5, 8.0, 9.5, 8.0, 9.0),
        "sources": "https://www.amity.edu",
        "explanation": "Massive student population and wide program variety create substantial operational need for policy & curriculum Q&A automation.",
    },
    {
        "name": "Lovely Professional University (LPU)",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Phagwara, Punjab",
        "website": "https://www.lpu.in",
        "ai_prog_evidence": "Multiple AI, ML, and Data Science computing tracks across UG/PG programs.",
        "infra_evidence": "Extensive computing labs and CoEs with Google, Microsoft, AWS, and Cisco.",
        "research_evidence": "Centre for Research-Impactful Outcome (RIO), IoT/drone/computer-vision student innovation cells.",
        "scale_note": "One of India's largest single-campus private universities.",
        "scores": (8.0, 7.5, 8.0, 9.5, 8.0, 9.0),
        "sources": "https://www.lpu.in",
        "explanation": "Exceptional campus scale and corporate CoE density create high upside for cost-predictable, on-device SLM campus assistants.",
    },
    {
        "name": "Chandigarh University",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Gharuan, Punjab",
        "website": "https://www.cuchd.in",
        "ai_prog_evidence": "Dedicated AI/ML and Data Science engineering programs.",
        "infra_evidence": "AI/ML labs equipped with analytical software and campus servers.",
        "research_evidence": "DST-backed Technology Business Incubator (CU-TBI) and active patent/hackathon pipeline.",
        "scale_note": "Very large private university student body.",
        "scores": (8.0, 7.5, 7.5, 9.0, 8.0, 8.5),
        "sources": "https://www.cuchd.in",
        "explanation": "Strong startup incubation focus and high enrollment make it well suited for campus-wide AI literacy and local RAG deployment.",
    },
    {
        "name": "PES University",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Bengaluru, Karnataka",
        "website": "https://pes.edu",
        "ai_prog_evidence": "Strong CSE core with specialized AI/ML and data analytics tracks.",
        "infra_evidence": "High-end computing labs aligned with Bengaluru tech ecosystem needs.",
        "research_evidence": "Specialized centers for computing, machine learning, and data analytics.",
        "scale_note": "Large urban engineering university across Bengaluru campuses.",
        "scores": (8.5, 8.0, 8.0, 7.5, 8.5, 8.0),
        "sources": "https://pes.edu",
        "explanation": "Bengaluru industry proximity and strong computing culture foster rapid adoption of practical local AI tooling.",
    },
    {
        "name": "KIIT (Kalinga Institute of Industrial Technology)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Bhubaneswar, Odisha",
        "website": "https://kiit.ac.in",
        "ai_prog_evidence": "School of Computer Engineering offers specialized AI & Data Science UG/PG curricula.",
        "infra_evidence": "Dedicated CSE computing facilities and digital campus systems (cse.kiit.ac.in).",
        "research_evidence": "Cognitive Data Science & Machine Learning research groups inside School of Computer Engineering.",
        "scale_note": "Very large multi-school residential campus.",
        "scores": (8.0, 7.5, 7.5, 9.0, 7.5, 8.5),
        "sources": "https://kiit.ac.in | https://cse.kiit.ac.in",
        "explanation": "Strong eastern-India hub combining large student scale with active cognitive data science research groups.",
    },
    {
        "name": "KL University (Koneru Lakshmaiah Education Foundation)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Vaddeswaram, Andhra Pradesh",
        "website": "https://www.kluniversity.in",
        "ai_prog_evidence": "Dedicated departments covering AI & Robotics, Cloud Computing, and IoT.",
        "infra_evidence": "Modern coding hubs and industry-certification lab tracks.",
        "research_evidence": "Active emerging-tech innovation cells and applied engineering projects.",
        "scale_note": "Large residential campus across Andhra Pradesh & Hyderabad.",
        "scores": (8.5, 7.0, 8.0, 8.5, 8.0, 8.0),
        "sources": "https://www.kluniversity.in",
        "explanation": "Strong emphasis on emerging technologies and structured coding hubs supports practical SLM-based campus assistants.",
    },
    {
        "name": "Plaksha University",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Mohali, Punjab",
        "website": "https://plaksha.edu.in",
        "ai_prog_evidence": "Core engineering programs embed data science, AI, and cyber-physical systems across majors.",
        "infra_evidence": "State-of-the-art Maker Labs and modern data-engineering campus setup.",
        "research_evidence": "Academic partnerships with UC Berkeley, Purdue, and Cambridge for AI/robotics research.",
        "scale_note": "Small-to-medium newer tech university (high quality, lower current scale).",
        "scores": (9.0, 8.5, 8.5, 4.5, 9.0, 7.5),
        "sources": "https://plaksha.edu.in",
        "explanation": "Modern, AI-native campus built for experimentation; ideal pilot partner for next-gen agentic & on-device educational tools.",
    },
    {
        "name": "Symbiosis International (Deemed University)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Pune, Maharashtra",
        "website": "https://www.siu.edu.in",
        "ai_prog_evidence": "Engineering AI via SIT Pune plus AI/analytics integration across management, law, and media.",
        "infra_evidence": "Established multi-campus digital LMS and modern tech labs.",
        "research_evidence": "Multidisciplinary research spanning AI applications in healthcare, law, and business.",
        "scale_note": "Large multi-campus network headquartered in Pune.",
        "scores": (7.5, 7.5, 8.0, 8.5, 8.0, 8.5),
        "sources": "https://www.siu.edu.in",
        "explanation": "Cross-disciplinary breadth creates strong use cases for private academic assistants across non-CS departments too.",
    },
    {
        "name": "SASTRA Deemed University",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Thanjavur, Tamil Nadu",
        "website": "https://www.sastra.edu",
        "ai_prog_evidence": "AI integrated across CSE/ECE engineering tracks with deep learning and NLP coursework.",
        "infra_evidence": "Advanced computing labs and high-performance clusters for student/faculty work.",
        "research_evidence": "Strong academic research focus in deep learning, NLP, and applied computing.",
        "scale_note": "Large established residential campus.",
        "scores": (8.0, 8.0, 7.5, 7.5, 7.5, 7.5),
        "sources": "https://www.sastra.edu",
        "explanation": "Disciplined engineering culture and existing HPC exposure make it receptive to transparent, local AI infrastructure.",
    },
    {
        "name": "SVKM's NMIMS (MPSTME)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Mumbai, Maharashtra",
        "website": "https://www.nmims.edu",
        "ai_prog_evidence": "MPSTME offers specialized programs in Artificial Intelligence, Data Science, and Cybersecurity.",
        "infra_evidence": "Modern urban computing labs and enterprise LMS systems across campuses.",
        "research_evidence": "Growing applied AI & analytics output across engineering and management schools.",
        "scale_note": "Large multi-campus network anchored in Mumbai.",
        "scores": (7.5, 7.0, 8.0, 8.5, 8.0, 8.0),
        "sources": "https://www.nmims.edu",
        "explanation": "Enterprise-aligned urban university with high compliance/privacy expectations suited to private on-device AI.",
    },
    {
        "name": "Woxsen University",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Hyderabad, Telangana",
        "website": "https://woxsen.edu.in",
        "ai_prog_evidence": "B.Tech CSE tracks in AI, Data Science, and Machine Learning.",
        "infra_evidence": "Dedicated AI Research Centre (AIRC) portal and modern campus tech infrastructure.",
        "research_evidence": "Applied AI labs and collaborative research focus via AIRC (airc.woxsen.edu.in).",
        "scale_note": "Emerging private residential campus (smaller than legacy deemed universities).",
        "scores": (8.5, 8.0, 8.0, 5.5, 8.5, 7.5),
        "sources": "https://woxsen.edu.in | https://airc.woxsen.edu.in",
        "explanation": "High appetite for modern AI differentiation and an existing dedicated AI Research Centre create strong alignment.",
    },
    {
        "name": "Graphic Era (Deemed to be University)",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Dehradun, Uttarakhand",
        "website": "https://geu.ac.in",
        "ai_prog_evidence": "B.Tech CSE with dedicated AI & Data Science tracks.",
        "infra_evidence": "Dedicated AI & High-Performance Computing (HPC) Centre on campus.",
        "research_evidence": "Growing applied AI research output and regional engineering leadership.",
        "scale_note": "Medium-to-large regional multi-campus university.",
        "scores": (8.0, 7.5, 8.0, 7.5, 7.5, 7.5),
        "sources": "https://geu.ac.in",
        "explanation": "Existing AI & HPC Centre indicates real willingness to invest in on-premise compute rather than relying solely on cloud APIs.",
    },
    {
        "name": "UPES",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Dehradun, Uttarakhand",
        "website": "https://www.upes.ac.in",
        "ai_prog_evidence": "Domain-specialized B.Tech AI/Data Science tracks (energy, mobility, cloud, cybersecurity).",
        "infra_evidence": "Industry-aligned computing labs backed by Microsoft, IBM, and L&T alliances.",
        "research_evidence": "Applied automation, logistics, and cybersecurity research labs.",
        "scale_note": "Large specialized private campus.",
        "scores": (7.5, 7.0, 8.0, 7.5, 8.0, 7.5),
        "sources": "https://www.upes.ac.in",
        "explanation": "Strong domain-specific industry alliances make UPES a natural fit for specialized document-grounded RAG assistants.",
    },
    {
        "name": "Sathyabama Institute of Science and Technology",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Chennai, Tamil Nadu",
        "website": "https://www.sathyabama.ac.in",
        "ai_prog_evidence": "UG/PG programs in AI & Data Science and computing disciplines.",
        "infra_evidence": "Campus computing infrastructure and digital academic portals.",
        "research_evidence": "Dedicated Centre for Research covering engineering & computational sciences.",
        "scale_note": "Large residential Chennai campus.",
        "scores": (7.5, 7.0, 7.5, 8.0, 7.0, 7.5),
        "sources": "https://www.sathyabama.ac.in",
        "explanation": "Large Chennai engineering hub with steady research activity and strong potential demand for student academic assistants.",
    },
    {
        "name": "Christ University",
        "type": "Deemed-to-be University (UGC Sec. 3)",
        "city_state": "Bengaluru, Karnataka",
        "website": "https://christuniversity.in",
        "ai_prog_evidence": "UG/PG programs in Artificial Intelligence, Data Science, and Cloud Technology.",
        "infra_evidence": "Dedicated computer labs and incubator cells across Bengaluru & NCR/Pune campuses.",
        "research_evidence": "Growing interdisciplinary data-science and computing research initiatives.",
        "scale_note": "Large multi-campus university with substantial non-engineering base too.",
        "scores": (7.5, 6.5, 7.5, 8.5, 7.5, 8.0),
        "sources": "https://christuniversity.in",
        "explanation": "Large multidisciplinary student body in Bengaluru provides broad institutional demand for policy & syllabus Q&A.",
    },
    {
        "name": "Galgotias University",
        "type": "State Private University (UGC Sec. 2(f))",
        "city_state": "Greater Noida, Uttar Pradesh",
        "website": "https://www.galgotiasuniversity.edu.in",
        "ai_prog_evidence": "Dedicated AI & ML computing cohorts within School of Computing Science & Engineering.",
        "infra_evidence": "Corporate cloud/AI lab alliances (e.g., Microsoft, AWS) supporting student computing.",
        "research_evidence": "Data not uniformly verified for deep foundational AI research centers (marked neutrally).",
        "scale_note": "Very large NCR private university enrollment.",
        "scores": (7.5, 6.0, 7.5, 9.0, 7.5, 8.5),
        "sources": "https://www.galgotiasuniversity.edu.in",
        "explanation": "Large student cohort and strong NCR presence yield high demand for scalable, affordable, local syllabus-support tools.",
    },
]

assert len(UNIVERSITIES) == 25, f"Expected 25 universities, got {len(UNIVERSITIES)}"


def compute_score(scores: tuple[float, ...]) -> float:
    w = list(WEIGHTS.values())
    return round(10.0 * sum(s * wt for s, wt in zip(scores, w)), 2)


def main() -> None:
    rows = []
    for u in UNIVERSITIES:
        ai_p, res, infra, scale, adopt, demand = u["scores"]
        final = compute_score(u["scores"])
        rows.append(
            {
                "University": u["name"],
                "Type": u["type"],
                "City & State": u["city_state"],
                "Official Website": u["website"],
                "AI/ML Programmes Evidence": u["ai_prog_evidence"],
                "Digital Infrastructure Evidence": u["infra_evidence"],
                "Research & Innovation Evidence": u["research_evidence"],
                "Scale Note": u["scale_note"],
                "AI Programmes (25%)": ai_p,
                "Research & Innovation (20%)": res,
                "Digital Infra (20%)": infra,
                "Student Scale (15%)": scale,
                "Tech Adoption (10%)": adopt,
                "Campus AI Demand (10%)": demand,
                "Weighted Score (0-100)": final,
                "Source URLs": u["sources"],
                "Rationale": u["explanation"],
            }
        )

    rows.sort(key=lambda r: r["Weighted Score (0-100)"], reverse=True)
    for rank, r in enumerate(rows, start=1):
        r["Rank"] = rank

    ordered_cols = [
        "Rank",
        "University",
        "Type",
        "City & State",
        "Official Website",
        "Weighted Score (0-100)",
        "AI Programmes (25%)",
        "Research & Innovation (20%)",
        "Digital Infra (20%)",
        "Student Scale (15%)",
        "Tech Adoption (10%)",
        "Campus AI Demand (10%)",
        "AI/ML Programmes Evidence",
        "Digital Infrastructure Evidence",
        "Research & Innovation Evidence",
        "Scale Note",
        "Rationale",
        "Source URLs",
    ]
    df = pd.DataFrame(rows)[ordered_cols]

    # 1. Save CSV
    csv_path = RESEARCH_DIR / "university_rankings.csv"
    df.to_csv(csv_path, index=False)

    # 2. Save formatted XLSX with live Excel weighted formula
    xlsx_path = RESEARCH_DIR / "university_rankings.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "University Rankings"

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    top5_fill = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    ws.append(ordered_cols)
    for col_idx in range(1, len(ordered_cols) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border
    ws.row_dimensions[1].height = 34

    for row_idx, r in enumerate(rows, start=2):
        values = [r[col] for col in ordered_cols]
        ws.append(values)
        # Replace static Weighted Score cell (col F) with live Excel formula!
        ws.cell(
            row=row_idx,
            column=6,
            value=(
                f"=ROUND(10*(G{row_idx}*'Scoring Rubric'!$B$2"
                f"+H{row_idx}*'Scoring Rubric'!$B$3"
                f"+I{row_idx}*'Scoring Rubric'!$B$4"
                f"+J{row_idx}*'Scoring Rubric'!$B$5"
                f"+K{row_idx}*'Scoring Rubric'!$B$6"
                f"+L{row_idx}*'Scoring Rubric'!$B$7),2)"
            ),
        )
        for col_idx in range(1, len(ordered_cols) + 1):
            c = ws.cell(row=row_idx, column=col_idx)
            c.border = thin_border
            c.alignment = Alignment(vertical="top", wrap_text=True)
            if r["Rank"] <= 5:
                c.fill = top5_fill
            if col_idx == 6:
                c.font = Font(bold=True, color="1E40AF")

    col_widths = {
        1: 6, 2: 34, 3: 16, 4: 24, 5: 28, 6: 16,
        7: 12, 8: 12, 9: 12, 10: 12, 11: 12, 12: 12,
        13: 36, 14: 36, 15: 36, 16: 30, 17: 38, 18: 34,
    }
    for col_idx, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.freeze_panes = "C2"

    # Sheet 2: Scoring Rubric
    ws_rubric = wb.create_sheet(title="Scoring Rubric")
    ws_rubric.append(["Criterion", "Weight", "Scale", "Description"])
    for col_idx in range(1, 5):
        c = ws_rubric.cell(row=1, column=col_idx)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center")
    rubric_rows = [
        ["AI & Data Science Academic Programmes", 0.25, "1–10", "Dedicated B.Tech/M.Tech/Ph.D. in AI, DS, ML, or specialized CS-AI tracks."],
        ["Research & Innovation Ecosystem", 0.20, "1–10", "AI research labs, CoEs, GPU/HPC clusters, publications, incubators, DST/industry labs."],
        ["Digital Infrastructure & Tech Readiness", 0.20, "1–10", "Campus computing labs, cloud/GPU partnerships (NVIDIA, AWS, Microsoft), LMS/digital systems."],
        ["Student Population & Campus Footprint", 0.15, "1–10", "Qualitative institutional scale tier (exact headcounts not uniformly audited; noted per row)."],
        ["Technology Adoption & Industry Alignment", 0.10, "1–10", "Industry collaborations, global university partnerships, NEP multidisciplinary readiness."],
        ["Potential Demand for Private Campus AI", 0.10, "1–10", "Fit for local/on-device AI assistants (query volume, policy complexity, privacy sensitivity)."],
    ]
    for rr in rubric_rows:
        ws_rubric.append(rr)
    ws_rubric.append(["Total Weight", "=SUM(B2:B7)", "", "Weights must sum to 1.00 (100%)."])
    for idx in range(2, 8):
        ws_rubric.cell(row=idx, column=2).number_format = "0%"
    ws_rubric.cell(row=8, column=2).number_format = "0%"
    ws_rubric.cell(row=8, column=1).font = Font(bold=True)
    ws_rubric.cell(row=8, column=2).font = Font(bold=True)
    ws_rubric.column_dimensions["A"].width = 40
    ws_rubric.column_dimensions["B"].width = 12
    ws_rubric.column_dimensions["C"].width = 10
    ws_rubric.column_dimensions["D"].width = 68

    wb.save(xlsx_path)

    # 3. Generate Markdown Report
    md_lines = [
        "# Part C — Scored Research: 25 Private Indian Universities for AI-Enabled Campuses",
        "",
        "> **Data Integrity & Methodology Notice:** This research uses **publicly available information only** (official university portals, NIRF references, and public IndiaAI/press disclosures accessed on December 27, 2026). Where exact, audited, comparable student enrollment numbers were not uniformly available from one standardized public dataset, scale is assessed qualitatively and marked transparently rather than fabricated. No university was contacted, and no representation of Reducate.ai or Planto.ai is claimed.",
        "",
        "## 1. Scoring Criteria & Weights (Total = 100%)",
        "",
        "| Criterion | Weight | Scale | What It Evaluates |",
        "|---|---|---|---|",
        "| AI & Data Science Academic Programmes | **25%** | 1–10 | Dedicated B.Tech/M.Tech/Ph.D. tracks in AI, Data Science, ML, or CS-AI specializations |",
        "| Research & Innovation Ecosystem | **20%** | 1–10 | Dedicated AI labs, Centers of Excellence, publications, DST/industry incubators |",
        "| Digital Infrastructure & Tech Readiness | **20%** | 1–10 | Computing labs, GPU/HPC clusters, cloud/AI alliances (NVIDIA, AWS, Microsoft), digital portals |",
        "| Student Scale & Campus Footprint | **15%** | 1–10 | Multi-campus / institutional scale (higher volume raises ROI of campus AI assistants) |",
        "| Technology Adoption & Industry Alignment | **10%** | 1–10 | Global partnerships, corporate CoEs, NEP multidisciplinary flexibility |",
        "| Potential Demand for Private Campus AI | **10%** | 1–10 | Need for privacy-first, local RAG Q&A over large academic policy/curriculum corpora |",
        "",
        "Formula (out of 100):  ",
        "`Weighted Score = 10 × (0.25·AI_Prog + 0.20·Research + 0.20·Infra + 0.15·Scale + 0.10·Adoption + 0.10·Demand)`",
        "",
        "Companion spreadsheet with **live Excel formulas**: [`university_rankings.xlsx`](university_rankings.xlsx) | CSV: [`university_rankings.csv`](university_rankings.csv)",
        "",
        "---",
        "",
        "## 2. Full Ranked Table (25 Universities)",
        "",
        "| Rank | University | Type | City & State | AI (25%) | Res (20%) | Infra (20%) | Scale (15%) | Adopt (10%) | Demand (10%) | **Score** | Website |",
        "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['Rank']} | **{r['University']}** | {r['Type']} | {r['City & State']} | "
            f"{r['AI Programmes (25%)']} | {r['Research & Innovation (20%)']} | {r['Digital Infra (20%)']} | "
            f"{r['Student Scale (15%)']} | {r['Tech Adoption (10%)']} | {r['Campus AI Demand (10%)']} | "
            f"**{r['Weighted Score (0-100)']:.2f}** | [{r['Official Website']}]({r['Official Website']}) |"
        )

    md_lines.extend([
        "",
        "---",
        "",
        "## 3. Why the Top 5 Ranked Universities Are the Strongest Candidates",
        "",
    ])
    for r in rows[:5]:
        md_lines.extend([
            f"### #{r['Rank']} — {r['University']} ({r['Weighted Score (0-100)']:.2f} / 100)",
            f"- **Location & Status:** {r['City & State']} · {r['Type']}",
            f"- **AI/ML Programmes:** {r['AI/ML Programmes Evidence']}",
            f"- **Digital Infrastructure:** {r['Digital Infrastructure Evidence']}",
            f"- **Research & Innovation:** {r['Research & Innovation Evidence']}",
            f"- **Why Strongest Candidate:** {r['Rationale']}",
            f"- **Sources:** {r['Source URLs']}",
            "",
        ])

    md_lines.extend([
        "---",
        "",
        "## 4. Detailed Notes & Evidence for Ranks 6–25",
        "",
    ])
    for r in rows[5:]:
        md_lines.extend([
            f"### #{r['Rank']} — {r['University']} ({r['Weighted Score (0-100)']:.2f} / 100)",
            f"- **Location & Status:** {r['City & State']} · {r['Type']} · {r['Official Website']}",
            f"- **AI/ML Programmes:** {r['AI/ML Programmes Evidence']}",
            f"- **Infrastructure:** {r['Digital Infrastructure Evidence']}",
            f"- **Research:** {r['Research & Innovation Evidence']}",
            f"- **Scale Note:** {r['Scale Note']}",
            f"- **Rationale:** {r['Rationale']}",
            f"- **Sources:** {r['Source URLs']}",
            "",
        ])

    md_lines.extend([
        "---",
        "",
        "## 5. Limitations & Unavailable Data",
        "",
        "- Exact audited full-time student headcounts and internal GPU/IT budgets are not uniformly published across all 25 private universities in a single standardized dataset. Rather than inventing numbers, `Scale Note` states this limitation transparently.",
        "- Scores reflect a **structured rubric synthesis** of publicly visible capabilities and should be treated as a **prioritization shortlist** for further institutional due diligence — not an official accreditation or ranking.",
        "- Institutions where deep foundational AI research labs could not be uniformly verified (e.g., Galgotias University) are scored conservatively without assuming absence of capability.",
    ])

    md_path = RESEARCH_DIR / "university_research.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    print(f"Generated:\n - {csv_path}\n - {xlsx_path}\n - {md_path}")
    print("\nTop 10 Preview:")
    print(df[["Rank", "University", "Weighted Score (0-100)"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
