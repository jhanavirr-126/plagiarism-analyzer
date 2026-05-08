from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import PyPDF2
import docx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from langdetect import detect
import io

from config import Config

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db = SQLAlchemy(app)

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Create upload folders if they don't exist
for folder in [app.config['UPLOAD_FOLDER'], app.config['OUTPUT_FOLDER'], 
               app.config['DATASET_FOLDER'], app.config['REPORTS_FOLDER']]:
    os.makedirs(folder, exist_ok=True)

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    analyses = db.relationship('Analysis', backref='user', lazy=True)

class Analysis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    filename = db.Column(db.String(200), nullable=False)
    file_type = db.Column(db.String(50), nullable=False)
    plagiarism_score = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    language = db.Column(db.String(50))
    report_path = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=datetime.now)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Helper Functions
def extract_text_from_txt(txt_path):
    """Extract text from a text file with automatic encoding detection"""
    encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252', 'utf-16', 'ascii', 'cp850', 'cp437']
    
    for encoding in encodings:
        try:
            with open(txt_path, 'r', encoding=encoding) as file:
                text = file.read()
                if text.strip():
                    return text
        except (UnicodeDecodeError, Exception):
            continue
    
    try:
        with open(txt_path, 'rb') as file:
            content = file.read()
            text = content.decode('utf-8', errors='replace')
            return text
    except Exception as e:
        print(f"Final fallback failed for {txt_path}: {e}")
        return ""

def extract_text_from_docx(docx_path):
    """Extract text from DOCX with error handling"""
    try:
        doc = docx.Document(docx_path)
        text = '\n'.join([para.text for para in doc.paragraphs if para.text.strip()])
        return text
    except Exception as e:
        print(f"Error extracting DOCX {docx_path}: {e}")
        return ""

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF with comprehensive error handling"""
    text = ""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                except Exception as e:
                    print(f"Error extracting page {page_num}: {e}")
                    continue
        return text.strip()
    except Exception as e:
        print(f"Error opening PDF {pdf_path}: {e}")
        return ""

def allowed_file(filename, file_type='document'):
    """Check if file extension is allowed"""
    if file_type == 'document':
        ALLOWED_EXTENSIONS = {'txt', 'pdf', 'doc', 'docx'}
    else:
        return False
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def clean_text(text):
    """Clean extracted text"""
    if not text:
        return ""
    text = text.replace('\x00', '').replace('\r\n', '\n').replace('\r', '\n')
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    return '\n'.join(lines)

def detect_language(text):
    try:
        return detect(text)
    except:
        return 'unknown'

def calculate_plagiarism(text1, text2):
    if not text1 or not text2 or len(text1.strip()) < 10 or len(text2.strip()) < 10:
        return 0.0
    
    text1 = text1.lower().strip()
    text2 = text2.lower().strip()
    
    try:
        vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 3))
        tfidf_matrix = vectorizer.fit_transform([text1, text2])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
        return similarity[0][0] * 100
    except Exception as e:
        print(f"Error in plagiarism calculation: {e}")
        return 0.0

def get_plagiarism_status(score):
    if score < app.config['LOW_THRESHOLD']:
        return 'green'
    elif score < app.config['MEDIUM_THRESHOLD']:
        return 'yellow'
    else:
        return 'red'

def create_pie_chart(score):
    """Create a professional pie chart centered with legend on the right side"""
    colors_map = {
        'green': '#28a745',
        'yellow': '#ffc107',
        'red': '#dc3545'
    }
    
    if score < 20:
        status = 'green'
    elif score < 40:
        status = 'yellow'
    else:
        status = 'red'
    
    # Create figure - wider for better centering
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), facecolor='white', 
                                     gridspec_kw={'width_ratios': [2.5, 1]})
    
    # Data for pie chart
    sizes = [score, 100-score]
    colors_list = [colors_map[status], '#e6e6fa']
    labels = [f'Plagiarized\n{score:.2f}%', f'Original\n{100-score:.2f}%']
    explode = (0.05, 0)
    
    # Create pie chart
    wedges, texts, autotexts = ax1.pie(
        sizes, 
        labels=labels, 
        colors=colors_list,
        autopct='%1.1f%%',
        startangle=90,
        explode=explode,
        shadow=True,
        textprops={'fontsize': 14, 'weight': 'bold', 'color': 'black'}
    )
    
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontsize(18)
        autotext.set_weight('bold')
    
    ax1.axis('equal')
    
    # Add legend on the right side
    ax2.axis('off')
    legend_text = [
        'PLAGIARISM LEVELS\n',
        '🟢 Green (<20%)',
        'Low Plagiarism',
        'Excellent originality\n',
        
        '🟡 Yellow (20-40%)',
        'Moderate Plagiarism',
        'Review required\n',
        
        '🔴 Red (>40%)',
        'High Plagiarism',
        'Major revision needed'
    ]
    
    y_pos = 0.85
    for i, text in enumerate(legend_text):
        if i == 0:
            ax2.text(0.1, y_pos, text, fontsize=14, weight='bold', 
                    verticalalignment='top', color='#333')
        elif 'Green' in text:
            ax2.text(0.1, y_pos, text, fontsize=12, weight='bold', 
                    verticalalignment='top', color='#28a745')
        elif 'Yellow' in text:
            ax2.text(0.1, y_pos, text, fontsize=12, weight='bold', 
                    verticalalignment='top', color='#ffc107')
        elif 'Red' in text:
            ax2.text(0.1, y_pos, text, fontsize=12, weight='bold', 
                    verticalalignment='top', color='#dc3545')
        else:
            ax2.text(0.1, y_pos, text, fontsize=10, 
                    verticalalignment='top', color='#666')
        
        if '\n' in text:
            y_pos -= 0.15
        else:
            y_pos -= 0.08
    
    # Save chart
    chart_path = os.path.join('reports', f'chart_{datetime.now().strftime("%Y%m%d_%H%M%S")}_{score:.0f}.png')
    plt.savefig(chart_path, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close()
    
    return chart_path

def generate_pdf_report(analysis_data, chart_path):
    """Generate a NEW formatted PDF report without boxes"""
    # Generate unique filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"plagiarism_report_{analysis_data['id']}_{timestamp}.pdf"
    pdf_path = os.path.join('output_reports', filename)
    
    # Create PDF
    doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=50, leftMargin=50,
                           topMargin=50, bottomMargin=50)
    
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=colors.HexColor('#8B0000'),
        spaceAfter=40,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'Heading',
        parent=styles['Heading2'],
        fontSize=18,
        textColor=colors.HexColor('#8B0000'),
        spaceAfter=15,
        spaceBefore=20,
        fontName='Helvetica-Bold',
        alignment=TA_LEFT
    )
    
    normal_style = ParagraphStyle(
        'Normal',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=10,
        fontName='Helvetica',
        leading=16
    )
    
    # MAIN TITLE
    story.append(Paragraph("PLAGIARISM ANALYSER", title_style))
    story.append(Spacer(1, 0.3*inch))
    
    # PLAGIARISM SCORE - Large, centered, colored with status on same line
    status_colors = {
        'green': '#28a745',
        'yellow': '#ffc107',
        'red': '#dc3545'
    }
    score_color = status_colors.get(analysis_data['status'], '#000000')
    
    # Status text
    status_text = {
        'green': 'LOW PLAGIARISM',
        'yellow': 'MODERATE PLAGIARISM',
        'red': 'HIGH PLAGIARISM'
    }
    
    # Combined score and status style
    combined_style = ParagraphStyle(
        'CombinedScore',
        parent=styles['Normal'],
        fontSize=48,
        textColor=colors.HexColor(score_color),
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        spaceAfter=10,
        leading=55
    )
    
    status_style = ParagraphStyle(
        'Status',
        parent=styles['Normal'],
        fontSize=20,
        textColor=colors.HexColor(score_color),
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        spaceAfter=30
    )
    
    # Score and status on separate lines but close together
    story.append(Paragraph(f"{analysis_data['score']:.2f}% {status_text[analysis_data['status']]}", combined_style))
    story.append(Spacer(1, 0.5*inch))
    
    # DOCUMENT INFORMATION - Simple list format
    story.append(Paragraph("Document Information", heading_style))
    
    info_text = f"""
    <b>Filename:</b> {analysis_data['filename']}<br/>
    <b>File Type:</b> {analysis_data['file_type'].upper()}<br/>
    <b>Language:</b> {analysis_data['language'].upper()}<br/>
    <b>Analysis Date:</b> {analysis_data['date']}
    """
    
    story.append(Paragraph(info_text, normal_style))
    story.append(Spacer(1, 0.4*inch))
    
    # VISUAL ANALYSIS - Chart centered below heading
    story.append(Paragraph("Visual Analysis", heading_style))
    
    if chart_path and os.path.exists(chart_path):
        # Add the chart centered
        img = Image(chart_path, width=7*inch, height=3.5*inch)
        img.hAlign = 'CENTER'
        story.append(img)
        story.append(Spacer(1, 0.4*inch))
    
    # INTERPRETATION
    story.append(Paragraph("Interpretation & Recommendations", heading_style))
    
    if analysis_data['status'] == 'green':
        interpretation = """
        <b>Result: EXCELLENT</b><br/><br/>
        Your document shows less than 20% similarity with existing content. 
        This indicates strong originality and proper citation practices. 
        The content is considered safe for submission.<br/><br/>
        <b>Recommendations:</b><br/>
        • Continue maintaining good academic integrity practices<br/>
        • Ensure all sources are properly cited<br/>
        • Keep developing original ideas and arguments
        """
    elif analysis_data['status'] == 'yellow':
        interpretation = """
        <b>Result: CAUTION REQUIRED</b><br/><br/>
        Your document shows 20-40% similarity with existing content. 
        While some similarity is acceptable, this level requires review.<br/><br/>
        <b>Recommendations:</b><br/>
        • Review and paraphrase sections with high similarity<br/>
        • Ensure all sources are properly cited<br/>
        • Add more original analysis and commentary<br/>
        • Consider reorganizing content
        """
    else:
        interpretation = """
        <b>Result: HIGH PLAGIARISM DETECTED</b><br/><br/>
        Your document shows more than 40% similarity with existing content. 
        This requires immediate attention and significant revision.<br/><br/>
        <b>Recommendations:</b><br/>
        • Major revision required before submission<br/>
        • Review sources and ensure proper citations<br/>
        • Paraphrase content using your own words<br/>
        • Add substantial original analysis<br/>
        • Consult with your instructor
        """
    
    story.append(Paragraph(interpretation, normal_style))
    story.append(Spacer(1, 0.5*inch))
    
    # FOOTER
    footer_text = f"""
    <para align='center'>
    <font size='9' color='grey'>
    Generated by Plagiarism Analyser System<br/>
    K N S Institute of Technology, Bengaluru<br/>
    © {datetime.now().year} - For Academic Use Only
    </font>
    </para>
    """
    story.append(Paragraph(footer_text, normal_style))
    
    # Build PDF
    doc.build(story)
    
    return pdf_path

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))
        
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, email=email, password=hashed_password)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'danger')
    
    return render_template('login.html')

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username, is_admin=True).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials!', 'danger')
    
    return render_template('admin_login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    
    user_analyses = Analysis.query.filter_by(user_id=current_user.id).order_by(Analysis.created_at.desc()).all()
    return render_template('dashboard.html', analyses=user_analyses)

@app.route('/admin_dashboard')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied!', 'danger')
        return redirect(url_for('dashboard'))
    
    all_users = User.query.all()
    all_analyses = Analysis.query.order_by(Analysis.created_at.desc()).all()
    
    return render_template('admin_dashboard.html', users=all_users, analyses=all_analyses)

@app.route('/upload_analysis', methods=['GET', 'POST'])
@login_required
def upload_analysis():
    if request.method == 'POST':
        file = request.files.get('file')
        
        if not file:
            flash('No file selected!', 'danger')
            return redirect(url_for('upload_analysis'))
        
        filename = secure_filename(file.filename)
        
        if not allowed_file(filename, 'document'):
            flash('Invalid file format! Only TXT, PDF, DOC, and DOCX files are allowed.', 'danger')
            return redirect(url_for('upload_analysis'))
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        ext = filename.rsplit('.', 1)[1].lower()
        
        try:
            if ext == 'pdf':
                text = extract_text_from_pdf(filepath)
            elif ext in ['doc', 'docx']:
                text = extract_text_from_docx(filepath)
            else:
                text = extract_text_from_txt(filepath)
            
            text = clean_text(text)
            
            if not text or len(text.strip()) < 10:
                flash('Could not extract text from file. Please check file content.', 'danger')
                return redirect(url_for('upload_analysis'))
                
        except Exception as e:
            flash(f'Error processing file: {str(e)}', 'danger')
            return redirect(url_for('upload_analysis'))
        
        try:
            language = detect_language(text)
        except:
            language = 'unknown'
        
        dataset_files = os.listdir(app.config['DATASET_FOLDER'])
        max_score = 0
        
        if not dataset_files:
            sample_texts = [
                "This is a sample text for plagiarism detection.",
                "The quick brown fox jumps over the lazy dog.",
                "Plagiarism is the act of using someone else's work without attribution.",
                "Machine learning algorithms detect similarities between documents.",
                "Natural language processing helps computers understand human language."
            ]
            
            for ref_text in sample_texts:
                score = calculate_plagiarism(text, ref_text)
                if score > max_score:
                    max_score = score
        else:
            for ref_file in dataset_files:
                if ref_file.startswith('.'):
                    continue
                    
                ref_path = os.path.join(app.config['DATASET_FOLDER'], ref_file)
                
                if not os.path.isfile(ref_path):
                    continue
                
                if '.' not in ref_file:
                    continue
                    
                ref_ext = ref_file.rsplit('.', 1)[1].lower()
                
                try:
                    if ref_ext == 'pdf':
                        ref_text = extract_text_from_pdf(ref_path)
                    elif ref_ext in ['doc', 'docx']:
                        ref_text = extract_text_from_docx(ref_path)
                    elif ref_ext == 'txt':
                        ref_text = extract_text_from_txt(ref_path)
                    else:
                        continue
                    
                    ref_text = clean_text(ref_text)
                    
                    if not ref_text or len(ref_text.strip()) < 10:
                        continue
                    
                    score = calculate_plagiarism(text, ref_text)
                    if score > max_score:
                        max_score = score
                        
                except Exception as e:
                    print(f"Error processing {ref_file}: {e}")
                    continue
        
        status = get_plagiarism_status(max_score)
        
        try:
            chart_path = create_pie_chart(max_score)
        except Exception as e:
            print(f"Error creating chart: {e}")
            chart_path = None
        
        analysis_data = {
            'id': current_user.id,
            'filename': filename,
            'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'file_type': ext,
            'language': language,
            'score': max_score,
            'status': status
        }
        
        try:
            report_path = generate_pdf_report(analysis_data, chart_path)
        except Exception as e:
            print(f"Error generating report: {e}")
            report_path = None
        
        try:
            new_analysis = Analysis(
                user_id=current_user.id,
                filename=filename,
                file_type=ext,
                plagiarism_score=max_score,
                status=status,
                language=language,
                report_path=report_path
            )
            
            db.session.add(new_analysis)
            db.session.commit()
            
            flash(f'Analysis complete! Plagiarism score: {max_score:.2f}%', 'success')
            return redirect(url_for('result', analysis_id=new_analysis.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error saving analysis: {str(e)}', 'danger')
            return redirect(url_for('upload_analysis'))
    
    return render_template('upload_analysis.html')

@app.route('/result/<int:analysis_id>')
@login_required
def result(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    
    if not current_user.is_admin and analysis.user_id != current_user.id:
        flash('Access denied!', 'danger')
        return redirect(url_for('dashboard'))
    
    return render_template('result.html', analysis=analysis)

@app.route('/download_report/<int:analysis_id>')
@login_required
def download_report(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    
    if not current_user.is_admin and analysis.user_id != current_user.id:
        flash('Access denied!', 'danger')
        return redirect(url_for('dashboard'))
    
    # Check if report exists
    if not analysis.report_path or not os.path.exists(analysis.report_path):
        flash('Report file not found. Regenerating...', 'warning')
        
        # Regenerate the report
        try:
            chart_path = create_pie_chart(analysis.plagiarism_score)
            
            analysis_data = {
                'id': analysis.user_id,
                'filename': analysis.filename,
                'date': analysis.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'file_type': analysis.file_type,
                'language': analysis.language or 'unknown',
                'score': analysis.plagiarism_score,
                'status': analysis.status
            }
            
            report_path = generate_pdf_report(analysis_data, chart_path)
            
            # Update database
            analysis.report_path = report_path
            db.session.commit()
            
        except Exception as e:
            flash(f'Error regenerating report: {str(e)}', 'danger')
            return redirect(url_for('result', analysis_id=analysis_id))
    
    try:
        return send_file(
            analysis.report_path,
            as_attachment=True,
            download_name=f"plagiarism_report_{analysis_id}_{datetime.now().strftime('%Y%m%d')}.pdf",
            mimetype='application/pdf'
        )
    except Exception as e:
        flash(f'Error downloading report: {str(e)}', 'danger')
        return redirect(url_for('result', analysis_id=analysis_id))

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        new_password = request.form['new_password']
        
        user = User.query.filter_by(email=email).first()
        
        if user:
            user.password = generate_password_hash(new_password)
            db.session.commit()
            flash('Password reset successful! Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Email not found!', 'danger')
    
    return render_template('forgot_password.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@plagiarism.com',
                password=generate_password_hash('admin123'),
                is_admin=True
            )
            db.session.add(admin)
            db.session.commit()
    
    app.run(debug=True)