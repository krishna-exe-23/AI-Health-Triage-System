from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import mysql.connector
from config import DB_CONFIG, SECRET_KEY
from datetime import datetime

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ---------------- Automatic Database & Table Setup ----------------
def init_db():
    """Ensure the database and all required tables exist before running the app."""
    # 1. Ensure Database Exists
    server_config = DB_CONFIG.copy()
    target_db = server_config.pop('database', 'ai_health_triage')
    
    conn = mysql.connector.connect(**server_config)
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{target_db}`")
    cursor.close()
    conn.close()

    # 2. Ensure Tables Exist
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Patients Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            age INT NOT NULL,
            gender VARCHAR(20) NOT NULL,
            phone VARCHAR(20),
            email VARCHAR(100),
            password VARCHAR(255) DEFAULT 'patient123',
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Safely migrate existing patients table if password column is missing
    try:
        cursor.execute("ALTER TABLE patients ADD COLUMN password VARCHAR(255) DEFAULT 'patient123'")
    except mysql.connector.Error:
        pass
    
    # Doctors Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            specialization VARCHAR(100) NOT NULL,
            phone VARCHAR(20),
            email VARCHAR(100),
            password VARCHAR(255) DEFAULT 'doctor123',
            experience VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Safely migrate existing doctors table if password column is missing
    try:
        cursor.execute("ALTER TABLE doctors ADD COLUMN password VARCHAR(255) DEFAULT 'doctor123'")
    except mysql.connector.Error:
        pass
    
    # Triage Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS triage (
            id INT AUTO_INCREMENT PRIMARY KEY,
            patient_id INT NOT NULL,
            symptoms TEXT NOT NULL,
            temperature VARCHAR(20),
            severity VARCHAR(20) NOT NULL,
            ai_diagnosis TEXT,
            recommendation TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
        )
    """)
    
    # Appointments Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            patient_id INT NOT NULL,
            doctor_id INT NOT NULL,
            appointment_date DATE NOT NULL,
            appointment_time TIME NOT NULL,
            status VARCHAR(50) DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    cursor.close()
    conn.close()


# ---------------- Database Connection ----------------
def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# ---------------- AI Triage Knowledge Base ----------------
SYMPTOMS_DB = {
    'fever': {
        'severity': 'Moderate',
        'conditions': ['Viral Infection', 'Influenza', 'Common Cold'],
        'advice': 'Rest well, drink plenty of fluids, monitor temperature regularly. If fever exceeds 39°C or persists beyond 3 days, consult a doctor immediately.'
    },
    'cough': {
        'severity': 'Mild',
        'conditions': ['Common Cold', 'Bronchitis', 'Allergic Reaction'],
        'advice': 'Stay hydrated, use warm fluids, avoid cold beverages. Try honey and ginger tea. Consult a doctor if cough lasts more than 2 weeks.'
    },
    'headache': {
        'severity': 'Mild',
        'conditions': ['Tension Headache', 'Migraine', 'Sinusitis'],
        'advice': 'Rest in a quiet dark room, stay hydrated, apply a cold compress. OTC painkillers may help. Consult a doctor if severe or persistent.'
    },
    'chest pain': {
        'severity': 'High',
        'conditions': ['Cardiac Issue', 'Angina', 'Muscle Strain'],
        'advice': 'SEEK IMMEDIATE MEDICAL ATTENTION. Chest pain can be serious. Call emergency services if accompanied by shortness of breath or sweating.'
    },
    'shortness of breath': {
        'severity': 'High',
        'conditions': ['Asthma', 'Pneumonia', 'Cardiac Issue'],
        'advice': 'SEEK EMERGENCY CARE IMMEDIATELY. Use a prescribed inhaler if asthmatic. Do not ignore.'
    },
    'stomach pain': {
        'severity': 'Moderate',
        'conditions': ['Gastritis', 'Food Poisoning', 'Indigestion'],
        'advice': 'Eat light, bland food. Stay hydrated. Avoid spicy or oily food. Consult a doctor if pain is severe or persistent.'
    },
    'vomiting': {
        'severity': 'Moderate',
        'conditions': ['Food Poisoning', 'Gastroenteritis', 'Motion Sickness'],
        'advice': 'Drink ORS or clear fluids in small sips. Eat bland food like rice and toast. Rest. Consult a doctor if blood appears or persists more than 24 hours.'
    },
    'sore throat': {
        'severity': 'Mild',
        'conditions': ['Pharyngitis', 'Common Cold', 'Tonsillitis'],
        'advice': 'Gargle with warm salt water, drink warm fluids, use throat lozenges. Consult a doctor if difficulty swallowing or high fever occurs.'
    },
    'fatigue': {
        'severity': 'Mild',
        'conditions': ['Anemia', 'Stress', 'Sleep Deprivation'],
        'advice': 'Ensure 7-8 hours of sleep, a balanced diet, and regular exercise. If persistent, get a blood test for anemia or thyroid.'
    },
    'dizziness': {
        'severity': 'Moderate',
        'conditions': ['Vertigo', 'Low Blood Pressure', 'Dehydration'],
        'advice': 'Sit or lie down immediately. Drink water. Avoid sudden movements. Consult a doctor if frequent or with other symptoms.'
    },
    'nausea': {
        'severity': 'Mild',
        'conditions': ['Indigestion', 'Motion Sickness', 'Pregnancy'],
        'advice': 'Eat small frequent meals, avoid strong odors, try ginger tea. Consult a doctor if severe or persistent.'
    },
    'rash': {
        'severity': 'Moderate',
        'conditions': ['Allergic Reaction', 'Eczema', 'Viral Infection'],
        'advice': 'Avoid scratching, apply calamine lotion, identify and avoid allergens. Consult a dermatologist if spreading or itchy.'
    },
    'back pain': {
        'severity': 'Moderate',
        'conditions': ['Muscle Strain', 'Sciatica', 'Disc Problem'],
        'advice': 'Apply hot or cold compress, rest, do gentle stretching. Maintain good posture. Consult a doctor if numbness occurs or persists more than 2 weeks.'
    },
    'joint pain': {
        'severity': 'Moderate',
        'conditions': ['Arthritis', 'Sprain', 'Gout'],
        'advice': 'Rest the joint, apply ice, take OTC painkillers. Consult a doctor if swelling or persistent.'
    }
}


def analyze_symptoms(symptoms_text, temperature=None):
    symptoms_lower = symptoms_text.lower()
    matched = []
    severities = []
    conditions = []
    advice = []

    for symptom, info in SYMPTOMS_DB.items():
        if symptom in symptoms_lower:
            matched.append(symptom)
            severities.append(info['severity'])
            conditions.extend(info['conditions'])
            advice.append(info['advice'])

    if temperature:
        try:
            temp = float(temperature)
            if temp >= 39.0:
                severities.append('High')
                advice.append('High temperature detected. Seek medical attention promptly.')
            elif temp >= 38.0:
                severities.append('Moderate')
                advice.append('Mild fever detected. Monitor and rest.')
        except (ValueError, TypeError):
            pass

    if 'High' in severities:
        overall_severity = 'High'
        priority = 'URGENT - Seek medical attention immediately!'
    elif 'Moderate' in severities:
        overall_severity = 'Moderate'
        priority = 'Schedule a doctor appointment within 24 hours.'
    elif 'Mild' in severities:
        overall_severity = 'Mild'
        priority = 'Self-care recommended. Consult a doctor if symptoms persist.'
    else:
        overall_severity = 'Unknown'
        priority = 'Symptoms not recognized. Please consult a doctor for proper diagnosis.'

    if matched:
        diagnosis = "Based on symptoms: {}. Possible conditions: {}.".format(
            ', '.join(set(matched)), ', '.join(set(conditions))
        )
    else:
        diagnosis = "Unable to identify specific condition. Please provide more detailed symptoms."

    recommendation = priority + "\n\n" + "\n\n".join(set(advice))
    return overall_severity, diagnosis, recommendation


# ---------------- Chatbot Logic ----------------
FAQ_RESPONSES = {
    'appointment': 'You can book an appointment by visiting the Appointments page and selecting a patient, doctor, date, and time.',
    'doctor': 'Our system has various doctors with different specializations. Visit the Doctors page to see all available doctors.',
    'symptom': 'You can use the AI Triage feature to analyze your symptoms. Just enter your symptoms and the system will provide diagnosis and recommendations.',
    'triage': 'AI Triage analyzes your symptoms using a medical knowledge base and provides possible conditions, severity level, and recommendations.',
    'hours': 'The hospital operates 24/7 for emergencies. Regular OPD hours are 9 AM to 5 PM, Monday to Saturday.',
    'emergency': 'For emergencies, call 911 or visit the nearest emergency room immediately. Do not wait.',
    'insurance': 'We accept most major insurance plans. Please contact our billing department for details.',
    'prescription': 'Prescriptions are provided by doctors after consultation. You can request a copy from your doctor.',
    'report': 'Medical reports can be collected from the lab or accessed online through your patient portal.',
    'hello': 'Hello! I am MediBot, your AI Health Assistant. How can I help you today?',
    'hi': 'Hi there! I am MediBot. Ask me about appointments, doctors, symptoms, or any health-related queries.',
    'hey': 'Hey! I am MediBot. How can I assist you with your health queries?',
    'thanks': 'You are welcome! Stay healthy and take care.',
    'thank': 'You are welcome! Stay healthy and take care.',
    'bye': 'Goodbye! Take care of your health.',
    'help': 'I can help you with: Appointments, Doctors, Symptoms, Triage, Emergency, Insurance, Hours, Reports. Just ask about any of these!',
    'fever': 'Fever can be caused by viral or bacterial infections. Rest, hydrate, and monitor temperature. If fever exceeds 39°C, consult a doctor.',
    'covid': 'COVID-19 symptoms include fever, cough, loss of smell/taste. If suspected, isolate and get tested. Seek medical help if breathing difficulty occurs.'
}


def get_chatbot_response(message):
    msg_lower = message.lower()
    for keyword, response in FAQ_RESPONSES.items():
        if keyword in msg_lower:
            return response
    return "I'm sorry, I didn't understand that. I can help with: Appointments, Doctors, Symptoms, Triage, Emergency, Insurance, Hours, Reports. Please ask about these topics."


# ---------------- Authentication Routes ----------------

@app.route('/patient-login', methods=['POST'])
def patient_login():
    email = request.form.get('email')
    password = request.form.get('password')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients WHERE email=%s AND password=%s", (email, password))
    patient = cursor.fetchone()
    cursor.close()
    conn.close()

    if patient:
        session['user_id'] = patient['id']
        session['user_name'] = patient['name']
        session['user_role'] = 'patient'
        session['patient_id'] = patient['id']
        flash(f'Welcome back, {patient["name"]}!', 'success')
        return redirect(url_for('triage'))
    else:
        flash('Invalid patient email or password.', 'danger')
        return redirect(url_for('index'))


@app.route('/doctor-login', methods=['POST'])
def doctor_login():
    email = request.form.get('email')
    password = request.form.get('password')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM doctors WHERE email=%s AND password=%s", (email, password))
    doctor = cursor.fetchone()
    cursor.close()
    conn.close()

    if doctor:
        session['user_id'] = doctor['id']
        session['user_name'] = doctor['name']
        session['user_role'] = 'doctor'
        session['doctor_id'] = doctor['id']
        flash(f'Welcome back, Dr. {doctor["name"]}!', 'success')
        return redirect(url_for('doctors'))
    else:
        flash('Invalid medical staff email or password.', 'danger')
        return redirect(url_for('index'))


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))


@app.route('/dashboard')
def dashboard():
    if session.get('user_role') == 'doctor':
        return redirect(url_for('doctors'))
    elif session.get('user_role') == 'patient':
        return redirect(url_for('patients'))
    return redirect(url_for('index'))


# ---------------- General Routes ----------------

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) AS count FROM patients")
    patient_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) AS count FROM doctors")
    doctor_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) AS count FROM triage")
    triage_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) AS count FROM appointments")
    appointment_count = cursor.fetchone()['count']
    cursor.close()
    conn.close()
    return render_template('index.html',
                           patient_count=patient_count,
                           doctor_count=doctor_count,
                           triage_count=triage_count,
                           appointment_count=appointment_count)


# ---------------- Patients CRUD ----------------
@app.route('/patients')
def patients():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients ORDER BY id DESC")
    patient_list = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('patients.html', patients=patient_list)


@app.route('/patients/add', methods=['GET', 'POST'])
def add_patient():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form.get('password', 'patient123')
        address = request.form['address']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO patients (name, age, gender, phone, email, password, address) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (name, age, gender, phone, email, password, address)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Patient added successfully!', 'success')
        return redirect(url_for('patients'))
    return render_template('add_patient.html')


@app.route('/patients/edit/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone']
        email = request.form['email']
        address = request.form['address']
        cursor.execute(
            "UPDATE patients SET name=%s, age=%s, gender=%s, phone=%s, email=%s, address=%s WHERE id=%s",
            (name, age, gender, phone, email, address, id)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Patient updated successfully!', 'success')
        return redirect(url_for('patients'))
    cursor.execute("SELECT * FROM patients WHERE id=%s", (id,))
    patient = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('edit_patient.html', patient=patient)


@app.route('/patients/delete/<int:id>')
def delete_patient(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM patients WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Patient deleted successfully!', 'success')
    return redirect(url_for('patients'))


# ---------------- Doctors CRUD ----------------
@app.route('/doctors')
def doctors():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM doctors ORDER BY id DESC")
    doctor_list = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('doctors.html', doctors=doctor_list)


@app.route('/doctors/add', methods=['GET', 'POST'])
def add_doctor():
    if request.method == 'POST':
        name = request.form['name']
        specialization = request.form['specialization']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form.get('password', 'doctor123')
        experience = request.form['experience']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO doctors (name, specialization, phone, email, password, experience) VALUES (%s, %s, %s, %s, %s, %s)",
            (name, specialization, phone, email, password, experience)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('doctors'))
    return render_template('add_doctor.html')


@app.route('/doctors/edit/<int:id>', methods=['GET', 'POST'])
def edit_doctor(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        specialization = request.form['specialization']
        phone = request.form['phone']
        email = request.form['email']
        experience = request.form['experience']
        cursor.execute(
            "UPDATE doctors SET name=%s, specialization=%s, phone=%s, email=%s, experience=%s WHERE id=%s",
            (name, specialization, phone, email, experience, id)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Doctor updated successfully!', 'success')
        return redirect(url_for('doctors'))
    cursor.execute("SELECT * FROM doctors WHERE id=%s", (id,))
    doctor = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('edit_doctor.html', doctor=doctor)


@app.route('/doctors/delete/<int:id>')
def delete_doctor(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM doctors WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Doctor deleted successfully!', 'success')
    return redirect(url_for('doctors'))


# ---------------- AI Triage ----------------
@app.route('/triage', methods=['GET', 'POST'])
def triage():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name FROM patients ORDER BY name")
    patient_list = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('triage.html', patients=patient_list)


@app.route('/triage/analyze', methods=['POST'])
def triage_analyze():
    patient_id = request.form['patient_id']
    symptoms = request.form['symptoms']
    temperature = request.form.get('temperature', None)

    severity, diagnosis, recommendation = analyze_symptoms(symptoms, temperature)

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO triage (patient_id, symptoms, temperature, severity, ai_diagnosis, recommendation) VALUES (%s, %s, %s, %s, %s, %s)",
        (patient_id, symptoms, temperature, severity, diagnosis, recommendation)
    )
    triage_id = cursor.lastrowid
    conn.commit()
    cursor.close()
    conn.close()
    flash('Triage analysis completed!', 'success')
    return redirect(url_for('triage_result', id=triage_id))


@app.route('/triage/result/<int:id>')
def triage_result(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT t.*, p.name AS patient_name FROM triage t
        JOIN patients p ON t.patient_id = p.id
        WHERE t.id=%s
    """, (id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('triage_result.html', result=result)


@app.route('/triage/history')
def triage_history():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT t.*, p.name AS patient_name FROM triage t
        JOIN patients p ON t.patient_id = p.id
        ORDER BY t.id DESC
    """)
    history = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('triage_history.html', history=history)


@app.route('/triage/delete/<int:id>')
def delete_triage(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM triage WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Triage record deleted!', 'success')
    return redirect(url_for('triage_history'))


# ---------------- Appointments CRUD ----------------
@app.route('/appointments')
def appointments():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT a.*, p.name AS patient_name, d.name AS doctor_name, d.specialization
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors d ON a.doctor_id = d.id
        ORDER BY a.id DESC
    """)
    appointment_list = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('appointments.html', appointments=appointment_list)


@app.route('/appointments/add', methods=['GET', 'POST'])
def add_appointment():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        patient_id = request.form['patient_id']
        doctor_id = request.form['doctor_id']
        appointment_date = request.form['appointment_date']
        appointment_time = request.form['appointment_time']
        status = request.form.get('status', 'Pending')
        cursor.execute(
            "INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, status) VALUES (%s, %s, %s, %s, %s)",
            (patient_id, doctor_id, appointment_date, appointment_time, status)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('appointments'))
    cursor.execute("SELECT id, name FROM patients ORDER BY name")
    patient_list = cursor.fetchall()
    cursor.execute("SELECT id, name, specialization FROM doctors ORDER BY name")
    doctor_list = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('add_appointment.html', patients=patient_list, doctors=doctor_list)


@app.route('/appointments/accept/<int:id>')
def accept_appointment(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE appointments SET status='Accepted' WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Appointment accepted successfully!', 'success')
    return redirect(url_for('appointments'))


@app.route('/appointments/reject/<int:id>')
def reject_appointment(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE appointments SET status='Rejected' WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Appointment rejected!', 'warning')
    return redirect(url_for('appointments'))


@app.route('/appointments/delete/<int:id>')
def delete_appointment(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM appointments WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Appointment deleted!', 'danger')
    return redirect(url_for('appointments'))


# ---------------- Chatbot Endpoint ----------------
@app.route('/chatbot', methods=['POST'])
def chatbot():
    data = request.get_json()
    message = data.get('message', '')
    response = get_chatbot_response(message)
    return jsonify({'response': response})


# ---------------- About ----------------
@app.route('/about')
def about():
    return render_template('about.html')


# ---------------- Run ----------------
if __name__ == '__main__':
    init_db()  # Automatically initializes MySQL DB and all tables
    app.run(debug=True)