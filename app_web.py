import csv
import io
import json
import os
from datetime import datetime
from flask import Flask, Response, render_template, request, redirect, url_for, session, send_file, flash
from db import get_db_connection, validate_user
from auth_utils import verify_password, hash_password
from config import DISTRICTS
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "gauteng_ems_2026_secure"
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # fixed typo
app.config['SESSION_COOKIE_HTTPONLY'] = True
UPLOAD_FOLDER = os.path.join(app.root_path, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

FIELDNAMES = ['incident', 'district', 'station', 'billing_class', 'capture_date', 'prf_filename', 'downloaded']
INCIDENT_RESPONDS_FIELDS = ['District', 'Stations', 'BillingClass', 'Date', 'PDF']

FLEET_LINKS = {
    'CITY OF JOHANNESBURG': {
        'label': '🚚 ACCESS COJ FLEET',
        'url': 'https://forms.cloud.microsoft/r/13gk3MujUU'
    },
    'CITY OF EKURHULENI': {
        'label': '🚚 ACCESS COE FLEET',
        'url': 'https://forms.cloud.microsoft/r/eXhPk34DnP'
    },
    'SEDIBENG': {
        'label': '🚚 ACCESS SED FLEET',
        'url': 'https://forms.cloud.microsoft/r/dMgzEGLagn'
    },
    'CITY OF TSHWANE': {
        'label': '🚚 ACCESS COT FLEET',
        'url': 'https://forms.cloud.microsoft/r/6ktYAMe0nD'  # assume Tshwane fleet
    },
    'WESTRAND': {
        'label': '🚚 ACCESS WR FLEET',
        'url': 'https://forms.cloud.microsoft/r/1Yi1W6H3mD'
    }
}

# 1. STATION DATA comes from config.DISTRICTS
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login/<role>', methods=['GET', 'POST'])
def login(role):
    error = None
    if request.method == 'POST':
        u_input = request.form.get('username', '').strip()
        p_input = request.form.get('password', '').strip()
        credentials_input = request.form.get('credentials', '').strip()
        district_input = request.form.get('district', '').strip()

        if role == 'finance' and credentials_input.lower() not in ('administrator', 'supervisor'):
            error = "Access Denied: only Administrator or Supervisor accounts may use the Finance portal."
        elif role == 'ems' and credentials_input.lower() != 'officer':
            error = "Access Denied: only Officer accounts may use the EMS portal."
        else:
            user = validate_user(u_input, p_input, credentials_input, district_input)
            if user:
                session.permanent = True
                session['user'] = user['Username']
                session['role'] = 'finance' if credentials_input.lower() in ('administrator', 'supervisor') else 'ems'
                if session['role'] == 'ems':
                    session['ems_district'] = district_input or user.get('District')
                else:
                    session.pop('ems_district', None)
                print(f"DEBUG LOGIN: role set to {session['role']}, district={session.get('ems_district')}")
                return redirect(url_for('dashboard_page'))
            else:
                error = "Invalid login details. Please verify your username, password, role, and district."

    return render_template(
        'login.html',
        role=role,
        error=error,
        districts=sorted(DISTRICTS.keys())
    )

@app.route('/submit')
def submit_page():
    # Allow public EMS submissions (no login required) while keeping finance access
    return render_template(
        'submit.html',
        districts=sorted(DISTRICTS.keys()),
        districts_map=DISTRICTS,
        districts_json=json.dumps(DISTRICTS)
    )

@app.route('/set_district', methods=['POST'])
def set_district():
    # Allow district selection for EMS submitters even if not logged in
    selected = request.form.get('selected_district', '').strip()
    if selected in FLEET_LINKS:
        session['ems_district'] = selected
        flash(f"District set to {selected}.", "success")
    else:
        flash("Please select a valid EMS district.", "danger")
    return redirect(url_for('dashboard_page'))

@app.route('/ems-district')
def ems_district_page():
    # Allow EMS district setup for public EMS submitters (no login required)
    return render_template(
        'ems_district.html',
        username=session.get('user'),
        role=session.get('role'),
        districts=sorted(DISTRICTS.keys())
    )


@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if session.get('role') != 'finance':
        return redirect(url_for('index'))

    error = None
    success = None
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Username FROM Users ORDER BY Username")
    users = [row[0] for row in cursor.fetchall()]

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        if not username or not new_password:
            error = 'Username and new password are required.'
        elif new_password != confirm_password:
            error = 'New password and confirmation do not match.'
        else:
            cursor.execute("SELECT ID FROM Users WHERE LOWER(Username) = LOWER(%s)", (username,))
            row = cursor.fetchone()
            if not row:
                error = 'Selected user was not found.'
            else:
                user_id = row[0]
                cursor.execute("UPDATE Users SET Password = %s WHERE ID = %s", (hash_password(new_password), user_id))
                conn.commit()
                success = f'Password for {username} has been safely reset.'

    cursor.close()
    conn.close()

    return render_template('reset_password.html', users=users, error=error, success=success)


@app.route('/dashboard')
def dashboard_page():
    print(f"DEBUG DASHBOARD: session contains {dict(session)}")
    current_role = str(session.get('role', '')).lower()

    if current_role not in ('finance', 'ems'):
        print(f"DEBUG: Access denied. Role is: '{current_role}'")
        return redirect(url_for('index'))

    selected_district = session.get('ems_district') if current_role == 'ems' else None
    if current_role == 'ems' and not selected_district:
        return redirect(url_for('ems_district_page'))
    
    responses = []
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT ID, incident AS Incident, District, Stations, BillingClass, Date, PDF, Downloaded FROM IncidentResponds ORDER BY ID DESC")
    responses = cursor.fetchall()
    cursor.close()
    conn.close()

    selected_district = session.get('ems_district') if current_role == 'ems' else None
    fleet_info = FLEET_LINKS.get(selected_district)

    return render_template(
        'dashboard.html',
        responses=responses,
        username=session.get('user'),
        role=current_role,
        selected_district=selected_district,
        fleet_info=fleet_info,
        districts=sorted(DISTRICTS.keys()),
        districts_map=DISTRICTS,
        districts_json=json.dumps(DISTRICTS)
    )

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/save', methods=['POST'])
def save():
    current_role = str(session.get('role', '')).lower()
    # Finance must be authenticated; EMS submissions may be anonymous (no login)
    if current_role == 'finance':
        pass

    incident = request.form.get('incident')
    district = request.form.get('district')
    station = request.form.get('station')
    billing_class = request.form.get('billing_class')
    date_value = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    downloaded = 'no'

    pdf_file = request.files.get('pdf_file')
    pdf_filename = ''
    if pdf_file and pdf_file.filename:
        if not pdf_file.filename.lower().endswith('.pdf'):
            flash("Only PDF files are allowed.", "danger")
            return redirect(url_for('submit_page'))
        pdf_filename = secure_filename(pdf_file.filename)
        saved_path = os.path.join(UPLOAD_FOLDER, pdf_filename)
        pdf_file.save(saved_path)
        print(f"DEBUG SAVE: saved PDF to {saved_path}")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO IncidentResponds
            (incident, District, Stations, BillingClass, Date, PDF, Downloaded)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (incident, district, station, billing_class, date_value, pdf_filename, downloaded)
    )
    conn.commit()
    cursor.close()
    conn.close()

    if district:
        session['ems_district'] = district

    return redirect(url_for('dashboard_page'))

@app.route('/download/<filename>')
def download_prf(filename):
    if session.get('role') != 'finance':
        return redirect(url_for('index'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute(
        "SELECT PDF FROM IncidentResponds WHERE PDF = %s",
        (filename,)
    )
    record = cursor.fetchone()
    cursor.close()

    if not record:
        conn.close()
        return redirect(url_for('dashboard_page'))

    cursor = conn.cursor()
    cursor.execute(
        "UPDATE IncidentResponds SET Downloaded = 'yes' WHERE PDF = %s",
        (filename,)
    )
    conn.commit()
    cursor.close()
    conn.close()

    file_path = os.path.join(UPLOAD_FOLDER, filename)
    if not os.path.exists(file_path):
        print(f"DEBUG DOWNLOAD: file not found on disk: {file_path}")
        flash("PDF not found on disk. Please check that the file was uploaded correctly.", "danger")
        return redirect(url_for('dashboard_page'))

    print(f"DEBUG DOWNLOAD: serving file {file_path}")
    flash(f"Downloading {filename}", "success")
    return send_file(file_path, as_attachment=True, download_name=filename)

@app.route('/clear_district')
def clear_district():
    if session.get('role') == 'ems':
        session.pop('ems_district', None)
        flash('EMS district selection cleared. Please choose again.', 'success')
    return redirect(url_for('dashboard_page'))

@app.route('/db_status')
def db_status():
    try:
        conn = get_db_connection()
        conn.ping(reconnect=True, attempts=1, delay=0)
        conn.close()
        return "MySQL connection OK", 200
    except Exception as err:
        return f"MySQL connection failed: {err}", 500


@app.route('/export')
def export():
    if session.get('role') != 'finance':
        return redirect(url_for('index'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT District, Stations, BillingClass, Date, PDF FROM IncidentResponds"
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=INCIDENT_RESPONDS_FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    output.seek(0)

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=EMS_Submissions.csv'}
    )



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)