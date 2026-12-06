# StylInto – Fashion E-Commerce Website

**StylInto** is a Django-powered fashion e-commerce platform featuring a modern shopping experience for men's, women's, and children's fashion.

<escape>🌐</escape> **Live Website:** https://stylinto-gwa9wvewr-varun-sahu-1221s-projects.vercel.app/

## Features

- Dynamic product catalogue and categories
- Product management through Django Admin
- User accounts and order management
- Responsive frontend design
- Cloudinary image storage
- SQLite for local development
- PostgreSQL for production

## Tech Stack

- **Backend:** Python, Django
- **Frontend:** HTML, CSS, JavaScript, Bootstrap
- **Database:** SQLite, PostgreSQL (Neon)
- **Media Storage:** Cloudinary
- **Deployment:** Vercel
- **Version Control:** Git, GitHub

## Installation

```bash
git clone https://github.com/Varun-Sahu-1221/stylinto.git
cd stylinto

python -m venv venv
venv\Scripts\activate

python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Configure the required environment variables in a `.env` file before running the project.

## Project Structure

```text
stylinto/
├── accounts/
├── config/
├── orders/
├── store/
├── static/
├── templates/
├── media/
├── manage.py
└── requirements.txt
```

## Deployment

Deployed on **Vercel**, with Neon PostgreSQL for production database management and Cloudinary for persistent media storage.

## Repository

https://github.com/Varun-Sahu-1221/stylinto

---

**StylInto – Redefining Everyday Fashion.**

**Template by ThemeVault.**
