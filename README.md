# Taxonomy-App-for-BINF6200
This repository houses the modules used to create my SQL, API, and Dash modules for the Taxonomy app for the BINF6200 final project

## Requirements 
Python 3.10 or newer. The two files containing your taxon nodes and taxon names. Both of the taxon files should be dmp files.

## Setup
In order to run the code make sure you have all the python files and taxon files in the same folder.

### Create virtual enviroment and install dependencies
Then open your terminal and create an enviroment and access that enviroment using the following commands:

<python3 -m venv venv.>
<source venv./bin/activate>        # Windows: venv.\Scripts\activate

Install dependencies using this line:

<pip install sqlmodel fastapi "uvicorn[standard]" dash requests>

you might have to install or update pip, in that case use the following line then repeat the previous command:

<python3 pip install --upgrade pip>

## Instructions
### Step 1: Build the database
Use the following bash command to build the database:

<python3 taxon_sql.py nodes.dmp names.dmp>

this creates taxon.db in the current folder

#### IMPORTANT ####
run this step only once.
if you run it twice without deleting the .db file it will add duplicate rows 

### Step 2: Start the API
in your terminal use the following bash command 

<uvicorn taxon_api:app --reload>

the API should run at "http://127.0.0.1:8000" 

leave this terminal running and open

### Step 3: Start the frontend
Open a second terminal and make sure you are in the same folder as the one we have been working in so far.
Then reactivate your virtual enviroment if needed.

then run the following bash command: 

<python3 front-end_app.py>

Then open ""http://127.0.0.1:8050" in your browser.

### To Stop the app: Ctrl+C in each terminal 

## Troubleshooting


<IndexError: list index out of range when running taxon_sql.py>	
You didn't pass both file names. Use python3 taxon_sql.py nodes.dmp names.dmp.

<Frontend shows "Error fetching search results">	
The API isn't running, or isn't on port 8000. Start it (Step 2), or change API_BASE at the top of front-end_app.py.

<API returns "no such table" or every search is empty>	
taxonomy.db is missing or empty, or uvicorn was started from a different folder than the one containing taxonomy.db. Rerun Step 1 and start uvicorn from that same folder.

<Taxon ... was not found page>	
That taxon ID isn't in your loaded data.

<Duplicate results in searches>
The database was loaded twice. Delete taxonomy.db and rerun Step 1.

<ModuleNotFoundError>
A dependency is missing. Rerun the pip install command above.
