"""Skill taxonomy and extraction: canonical name -> accepted spellings."""
import re

SKILLS = {
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript"],
    "SQL": ["sql", "mysql", "postgresql", "sqlite"],
    "HTML": ["html"],
    "CSS": ["css"],
    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"],
    "NLP": ["nlp", "natural language processing"],
    "Computer Vision": ["computer vision"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch", "torch"],
    "Scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
    "OpenCV": ["opencv", "opencv-python", "cv2"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "Streamlit": ["streamlit"],
    "React": ["react", "reactjs", "react.js"],
    "Docker": ["docker", "dockerfile"],
    "Git": ["git"],
    "AWS": ["aws", "amazon web services"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "LLM": ["llm", "llms", "large language model", "large language models"],
    "RAG": ["rag", "retrieval-augmented generation", "retrieval augmented generation"],
    "Excel": ["excel"],
    "Accounting": ["accounting"],
    "Finance": ["finance"],
    "Communication": ["communication", "communicating"],
    "Problem Solving": ["problem solving", "problem-solving"],
}


def _pattern(alias: str) -> re.Pattern:
    # Lookarounds stop "java" matching "javascript" and "git" matching "github".
    return re.compile(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", re.IGNORECASE)


PATTERNS = {name: [_pattern(a) for a in aliases] for name, aliases in SKILLS.items()}


def extract_skills(text: str) -> list[str]:
    return sorted(n for n, pats in PATTERNS.items() if any(p.search(text) for p in pats))
