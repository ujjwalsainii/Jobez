# Jobez — Job Portal Web Application

A full-stack job portal built with Python and Flask, where candidates can find and apply for jobs, and employers can post listings and manage applicants.

## Features

### For Candidates
- Register and log in as a job seeker
- Browse and search jobs by title or location
- Apply to jobs by uploading a resume (PDF) and writing a cover letter
- View all your applications from a personal dashboard

### For Employers
- Register and log in as an employer
- Post new job listings with title, description, location, and job type
- View all applicants for each listing and download their resumes
- Manage all posted jobs from an employer dashboard

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite with SQLAlchemy ORM
- **Authentication:** Flask-Login with hashed passwords (Werkzeug)
- **Frontend:** HTML, CSS, Tailwind CSS
- **File Handling:** Secure resume upload and access-controlled download

## Project Structure

```
Jobez/
├── app.py                  # Main application and all routes
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (not committed)
├── static/
│   └── app.js
└── templates/
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── jobs.html
    ├── job_detail.html
    ├── create_job.html
    ├── candidate_dashboard.html
    └── employer_dashboard.html
```

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/ujjwalsainii/Jobez.git
cd Jobez
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up environment variables
Create a `.env` file in the root directory:
```
SECRET_KEY=your_secret_key_here
DATABASE_URL=sqlite:///jobportal.db
```

### 4. Run the application
```bash
python app.py
```

Visit `http://127.0.0.1:5000` in your browser.

## Usage

- Go to `/register` to create an account as a **Candidate** or **Employer**
- Employers can post jobs from the dashboard or via the **Post Job** link
- Candidates can browse jobs at `/jobs`, search by title/location, and apply directly
- Use `/seed` in development to populate sample data for testing

## Screenshots

*(Coming soon)*

## Author

**Ujjwal Saini**  
[GitHub](https://github.com/ujjwalsainii) · [LinkedIn](https://linkedin.com/in/ujjwal-saini)
