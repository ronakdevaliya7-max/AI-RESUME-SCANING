"""
services/nlp.py — NLTK-based NLP utilities for text cleaning and keyword extraction
"""
import os
import re
import nltk

# Configure local nltk_data path
local_nltk_data = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".venv", "nltk_data"))
if os.path.exists(local_nltk_data) and local_nltk_data not in nltk.data.path:
    nltk.data.path.insert(0, local_nltk_data)

from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

# Download NLTK data if needed
try:
    stopwords.words('english')
    wordnet_lemmatizer = WordNetLemmatizer()
except LookupError:
    nltk.download('punkt')
    nltk.download('punkt_tab')
    nltk.download('stopwords')
    nltk.download('wordnet')
    nltk.download('averaged_perceptron_tagger')
    wordnet_lemmatizer = WordNetLemmatizer()


def clean_text(text: str) -> str:
    """
    Lowercase, remove non-alphabetic characters, remove stopwords and punctuation.
    Returns cleaned string of meaningful tokens.
    """
    text = text.lower()
    text = re.sub(r"[^a-z\s]", " ", text)      # keep only letters and spaces
    text = re.sub(r"\s+", " ", text).strip()

    tokens = word_tokenize(text)
    stop_words = set(stopwords.words('english'))
    
    tokens = [
        wordnet_lemmatizer.lemmatize(token)
        for token in tokens
        if token not in stop_words and token.isalpha() and len(token) > 2
    ]
    return " ".join(tokens)


def extract_keywords(text: str) -> list:
    """
    Extract meaningful keywords from text using NLTK.
    Filters out stop words and punctuation.
    Returns a list of unique lemmatized tokens.
    """
    text = text.lower()
    text = re.sub(r"[^a-z\s]", " ", text)
    tokens = word_tokenize(text)
    stop_words = set(stopwords.words('english'))

    keywords = list({
        wordnet_lemmatizer.lemmatize(token)
        for token in tokens
        if token not in stop_words and token.isalpha() and len(token) > 2
    })
    return keywords
