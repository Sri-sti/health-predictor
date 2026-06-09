from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Patient
from datetime import date
from groq import Groq

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///health.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'mira-health-secret-key'

db.init_app(app)

with app.app_context():
    db.create_all()

def get_ai_remarks(glucose, haemoglobin, cholesterol):
    client = Groq(api_key="my_api_key")
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": f"""A patient has the following blood test results:
                - Glucose: {glucose} mg/dL
                - Haemoglobin: {haemoglobin} g/dL
                - Cholesterol: {cholesterol} mg/dL
                Based on these values, provide a brief one sentence health 
                remark and possible health condition risk. Be concise and 
                professional."""
            }
        ],
        model="llama-3.3-70b-versatile",
    )
    return chat_completion.choices[0].message.content.strip()

# ─── READ - Home Page ───────────────────────────────────────
@app.route('/')
def index():
    patients = Patient.query.all()
    return render_template('index.html', patients=patients)

# ─── CREATE - Add Patient ────────────────────────────────────
@app.route('/add', methods=['GET', 'POST'])
def add_patient():
    if request.method == 'POST':
        full_name = request.form['full_name']
        dob = request.form['dob']
        email = request.form['email']
        glucose = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        # Validation - DOB cannot be future date
        dob_date = date.fromisoformat(dob)
        if dob_date >= date.today():
            flash('Date of Birth cannot be today or a future date!', 'danger')
            return redirect(url_for('add_patient'))

        # Validation - Email already exists
        existing = Patient.query.filter_by(email=email).first()
        if existing:
            flash('A patient with this email already exists!', 'danger')
            return redirect(url_for('add_patient'))

        remarks = get_ai_remarks(float(glucose), float(haemoglobin), float(cholesterol))

        new_patient = Patient(
            full_name=full_name,
            dob=dob,
            email=email,
            glucose=float(glucose),
            haemoglobin=float(haemoglobin),
            cholesterol=float(cholesterol),
            remarks=remarks
        )

        db.session.add(new_patient)
        db.session.commit()
        flash('Patient record added successfully!', 'success')
        return redirect(url_for('index'))

    return render_template('add.html')

# ─── UPDATE - Edit Patient ───────────────────────────────────
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):
    patient = Patient.query.get_or_404(id)

    if request.method == 'POST':
        patient.full_name = request.form['full_name']
        patient.dob = request.form['dob']
        patient.email = request.form['email']
        patient.glucose = float(request.form['glucose'])
        patient.haemoglobin = float(request.form['haemoglobin'])
        patient.cholesterol = float(request.form['cholesterol'])

        # Validation - DOB cannot be future date
        dob_date = date.fromisoformat(patient.dob)
        if dob_date >= date.today():
            flash('Date of Birth cannot be today or a future date!', 'danger')
            return redirect(url_for('edit_patient', id=id))

        patient.remarks = get_ai_remarks(patient.glucose, patient.haemoglobin, patient.cholesterol)
        db.session.commit()
        flash('Patient record updated successfully!', 'success')
        return redirect(url_for('index'))

    return render_template('edit.html', patient=patient)

# ─── DELETE - Delete Patient ─────────────────────────────────
@app.route('/delete/<int:id>')
def delete_patient(id):
    patient = Patient.query.get_or_404(id)
    db.session.delete(patient)
    db.session.commit()
    flash('Patient record deleted successfully!', 'danger')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)