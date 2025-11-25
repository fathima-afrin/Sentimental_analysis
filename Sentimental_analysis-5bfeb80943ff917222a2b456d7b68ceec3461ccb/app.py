import os, pandas as pd, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from app.preprocess import preprocess_text, find_text_column
from app.analytics import vader_label

try:
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
except NameError:
    BASE_DIR = os.getcwd()

DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'change_me')
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///" + os.path.join(BASE_DIR, "feedback_v5.db")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sector = db.Column(db.String(80), nullable=False)
    feedback = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

def load_csv(sector):
    path = os.path.join(DATA_DIR, f"{sector}_Sector.csv")
    if os.path.exists(path):
        try:
            return pd.read_csv(path, low_memory=False)
        except Exception:
            return pd.read_csv(path, encoding='latin-1', low_memory=False)
    return None

def analyze_df(df):
    if df is None or df.shape[0]==0:
        return {'positive':0,'neutral':0,'negative':0,'examples':{'positive':[],'neutral':[],'negative':[]}, 'total':0, 'positives_list':[]}
    text_col = find_text_column(df)
    if text_col is None:
        return {'positive':0,'neutral':0,'negative':0,'examples':{'positive':[],'neutral':[],'negative':[]}, 'total':0, 'positives_list':[]}
    texts = df[text_col].astype(str).fillna('').tolist()
    labels = []
    positives_list = []
    examples = {'positive': [], 'neutral': [], 'negative': []}
    for t in texts:
        clean = preprocess_text(t)
        label, score = vader_label(clean)
        labels.append(label)
        if label == 'positive':
            positives_list.append(clean)
        if label=='positive' and len(examples['positive'])<5:
            examples['positive'].append(clean)
        if label=='neutral' and len(examples['neutral'])<5:
            examples['neutral'].append(clean)
        if label=='negative' and len(examples['negative'])<5:
            examples['negative'].append(clean)
    pos = labels.count('positive')
    neu = labels.count('neutral')
    neg = labels.count('negative')
    return {'positive':pos,'neutral':neu,'negative':neg,'examples':examples,'total':len(texts),'positives_list':positives_list}

@app.route('/')
def home():
    sectors = ['Academic','Retail','Corporate','Government']
    stats = {}
    all_positive_comments = []
    for s in sectors:
        df = load_csv(s)
        res = analyze_df(df)
        stats[s] = res
        for p in res.get('positives_list', []):
            all_positive_comments.append(f"💬 {p}")
    unique_pos = list(dict.fromkeys(all_positive_comments))[:50]
    return render_template('home.html', stats=stats, flash_comments=unique_pos)

@app.route('/sector/<name>')
def sector(name):
    sectors = ['Academic','Retail','Corporate','Government']
    name_cap = name.capitalize()
    if name_cap not in sectors:
        return redirect(url_for('home'))
    df = load_csv(name_cap)
    analysis = analyze_df(df)
    return render_template('sector.html', sector=name_cap, analysis=analysis)

@app.route('/admin', methods=['GET','POST'])
def admin():
    error=None
    if request.method=='POST':
        user = request.form.get('username'); pwd=request.form.get('password')
        if user=='admin' and pwd=='admin':
            return redirect(url_for('admin_dashboard'))
        error='Invalid credentials'
    return render_template('admin_login.html', error=error)

@app.route('/admin/dashboard')
def admin_dashboard():
    files = [f for f in os.listdir(DATA_DIR) if f.endswith('.csv')]
    return render_template('admin_dashboard.html', files=files)

@app.route('/admin/upload', methods=['POST'])

def admin_upload():
    sector = request.form.get('sector')
    file = request.files.get('file')
    if file and sector:
        # convert all to csv
        try:
            import pandas as pd
            ext = file.filename.rsplit('.',1)[-1].lower()
            df=None
            if ext in ['xlsx','xls']:
                df=pd.read_excel(file)
            elif ext=='json':
                df=pd.read_json(file, convert_dates=False)
            else:
                df=pd.read_csv(file,low_memory=False)
            filename=f"{sector}_Sector.csv"
            path=os.path.join(DATA_DIR,filename)
            df.to_csv(path,index=False)
            flash('File uploaded & converted to CSV','success')
        except Exception as e:
            flash('Upload failed: '+str(e),'danger')
    return redirect(url_for('admin_dashboard'))


def init_db():
    db.create_all()
    print('DB created')

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--init-db', action='store_true')
    args = parser.parse_args()
    if args.init_db:
        init_db()
    else:
        app.run(debug=True, host='0.0.0.0', port=5000)
