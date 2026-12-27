import mysql.connector
from config import DB_CONFIG


def seed_database():
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # Patient data with Karnataka names, emails, and district addresses
    patients = [
        ('Basavaraj Patil', 35, 'Male', '+91 9876543210', 'basavaraj.patil@example.com', 'Navanagar, Bagalkot'),
        ('Lakshmi Hegde', 29, 'Female', '+91 9812345678', 'lakshmi.hegde@example.com', 'Kadri, Mangaluru'),
        ('Ramesh Gowda', 54, 'Male', '+91 9988776655', 'ramesh.gowda@example.com', 'Indiranagar, Bengaluru'),
        ('Ananya Bhat', 24, 'Female', '+91 9765432109', 'ananya.bhat@example.com', 'Gokulam, Mysuru'),
        ('Chetan Kumar', 42, 'Male', '+91 9654321098', 'chetan.kumar@example.com', 'Vidyanagar, Hubballi'),
        ('Soumya Kulkarni', 31, 'Female', '+91 9543210987', 'soumya.kulkarni@example.com', 'Tilakwadi, Belagavi'),
        ('Praveen Shetty', 38, 'Male', '+91 9432109876', 'praveen.shetty@example.com', 'Udupi Town, Udupi'),
        ('Kavya Deshmukh', 27, 'Female', '+91 9321098765', 'kavya.deshmukh@example.com', 'Brahampur, Kalaburagi'),
    ]

    # Doctor data with Karnataka names and specializations
    doctors = [
        ('Dr. Suresh General', 'General Physician', '+91 9123456789', 'dr.suresh@hospital.com', '12 Years'),
        ('Dr. Meena Kulkarni', 'Cardiology', '+91 9234567890', 'dr.meena@hospital.com', '15 Years'),
        ('Dr. Rajesh Verma', 'Pulmonology', '+91 9345678901', 'dr.rajesh@hospital.com', '8 Years'),
        ('Dr. Veena Bhat', 'Dermatology', '+91 9456789012', 'dr.veena@hospital.com', '10 Years'),
    ]

    # Insert Patients
    cursor.executemany(
        "INSERT INTO patients (name, age, gender, phone, email, address) VALUES (%s, %s, %s, %s, %s, %s)",
        patients
    )

    # Insert Doctors
    cursor.executemany(
        "INSERT INTO doctors (name, specialization, phone, email, experience) VALUES (%s, %s, %s, %s, %s)",
        doctors
    )

    conn.commit()
    cursor.close()
    conn.close()
    print("Database successfully populated with Karnataka sample data!")


if __name__ == '__main__':
    seed_database()