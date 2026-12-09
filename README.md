# Ensure you have MySQL downloaded (pkg-config is important)
- `brew install mysql pkg-config`
- or windows equivalent

# Also Django Python Framework
- `pip install django djangorestframework mysqlclient python-dotenv`

# Running the DB
The DB is created when running the project on your local environment.
The SQL files will build it.
Use YOUR OWN .env so Django can connect to it (see .env.ex)
So to keep data in sync we would have to pull and push constantly...
Also using https://codingjoe.dev/django-health-check/ healthcheck to monitor the DB/app itself

# Steps to set up
1. clone and checkout
2. Create the DB
- Log in to mysql as root; `mysql -u root -p`
```
CREATE USER 'tcg_app'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT ALL ON 471project_db.* TO 'tcg_app'@'localhost';
EXIT;
```

Load tables and sample data
```
mysql -u tcg_app -p < sql/schema.sql
mysql -u tcg_app -p 471project_db < sql/sample_data.sql
mysql -u tcg_app -p 471project_db -e "SELECT COUNT(*) FROM PRODUCT;"    # expect 10
```

3. Python setup
```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

4. Create your OWN .env
- copy over .env.ex and fill in your password from Step 2 and random secret key
- make sure this is .gitignore'd

5. Run it
```
# For my mac it is python3
python manage.py check
python manage.py migrate
python manage.py runserver
```

6. Check it
- http://127.0.0.1:8000/api/health
- it should get the check data

# Working on it
- start with `cd backend && source .venv/bin/activate && python manage.py runserver`
- turns on virtual env with Django!
- then starts the Django dev server on the url specified in .env (reads settings.py)


- If new package added make sure to run `pip install -r requirements.txt` again
- If adding a new package yourself, `pip install pkg-name` and then `pip freeze > requirements.txt` then make sure you commit the updated file.

# Libraries
- https://requests.readthedocs.io/en/latest/

# Frontend setup (Uses react + Vite)
In a second terminal:
```
cd frontend
npm install
npm run dev
```
If all goes well and **both servers are running at the same time**, the vite development server will forward all '/api/...' requests to 
Django on port 8000 (setup in `server.proxy` and `vite.config.js`).

Run `npm install` again anytime `package.json` changes post pull.

The above commands are written for windows, specifics may differ on a different operating system. If it is getting mad at you saying mysql, source,
or npm are not recognized, ensure you've installed Node.js, and are using the latest versions of MySql that you can find online. Be sure that you
are cd into the frontend, as it will not work if you aren't.

Errors and tracebacks for api functions show up in the `runserver` terminal for the backend.

# Trade Offer Valuations
Aiming for simple for this project

`Trade Offer = Market_Price x (1 - Margin) x Demand x Supply`
- Market_Price : TCGPlayer market price
- Margin : set gross profit margin
- Demand : based on card popularity
- Supply : based on current shop inventory

### Demand
- High : 1.10
- Normal : 1.00
- Low : 0.90

### Supply
- 0-2 copies : 1.10
- 3-5 copies : 1.00
- 6+ copies : 0.90

Demand and Supply tiers above acts as guidelines for managers in setting valuation rules.

### Bundled Trading Pricing
`Bundle Offer = SUM(Individual Offers) x Bundle Factor
- 1-4 cards : 1.00
- 5-9 cards : 0.95
- 10-24 : 0.90
- 25+ cards : 0.85

### Sample Logins! 
Use these to login to the website:

User_ID	    Role	        Login (email)	                Pass_Hash (Password)
1	        Customer	    mark.cawili@example.com	        placeholder_hash1
2	        Customer	    jensen.huang@example.com	    placeholder_hash2
3	        Customer	    poke.mon@example.com	        placeholder_hash3
4	        Manager	        ma.gic@cardshop.ca	            placeholder_hash4
5	        Clerk	        big.chungus@example.com	        placeholder_hash5
6	        Clerk	        mochi.icecream@cardshop.ca	    placeholder_hash6

Icons sourced ethically from https://game-icons.net/