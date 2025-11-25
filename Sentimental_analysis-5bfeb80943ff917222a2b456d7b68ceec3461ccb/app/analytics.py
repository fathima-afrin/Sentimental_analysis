import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
nltk.download('vader_lexicon', quiet=True)
sia = SentimentIntensityAnalyzer()

def vader_label(text):
    if not isinstance(text, str) or text.strip()=='':
        return 'neutral', 0.0
    s = sia.polarity_scores(text)
    c = s['compound']
    if c >= 0.05:
        return 'positive', c
    elif c <= -0.02:
        return 'negative', c
    else:
        return 'neutral', c
