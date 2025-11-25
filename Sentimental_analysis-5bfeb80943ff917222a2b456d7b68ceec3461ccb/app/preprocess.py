import re, string
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk import word_tokenize
import nltk
nltk.download('punkt', quiet=True)
nltk.download('stopwords', quiet=True)
nltk.download('wordnet', quiet=True)
nltk.download('omw-1.4', quiet=True)

stop_words = set(stopwords.words('english'))
lemmatizer = WordNetLemmatizer()

def preprocess_text(text):
    if not isinstance(text, str):
        return ""
    text = text.strip()
    text = text.lower()
    text = re.sub(r'<.*?>','', text)
    text = re.sub(r'http\\S+|www\\S+','', text)
    text = text.translate(str.maketrans('', '', string.punctuation))
    text = re.sub(r'\\s+',' ', text).strip()
    return text

def find_text_column(df):
    for c in df.columns:
        if any(k in c.lower() for k in ['feedback','comment','suggestion','review','message']):
            return c
    for c in df.columns:
        if df[c].dtype == object:
            return c
    return None
