# Smart Crop Recommendation System

Full-stack crop recommendation application using HTML, CSS, Bootstrap, JavaScript,
FastAPI, scikit-learn, SQLAlchemy and PostgreSQL.

## 1. Clean project structure

```text
smart_crop_recommendation/
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   └── schemas.py
├── artifacts/
│   ├── crop_model.joblib
│   ├── model_metrics.json
│   └── confusion_matrix.png
├── data/
│   └── Crop_recommendation.csv
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── scripts/
│   └── migrate_sqlite_to_postgres.py
├── tests/
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── train_model.py
```

Do not copy your virtual environment (`panda`, `.venv`), `.git` internals,
`__pycache__` folders or database passwords into a project ZIP or GitHub.

## 2. Requirements

- Python 3.11 or 3.12 recommended.
- PostgreSQL installed and running.
- A PostgreSQL database named `crop_recommendation`.
- The database user must have permission to create tables and read/write rows.

## 3. Create the PostgreSQL database

In pgAdmin:
1. Connect to your local PostgreSQL server.
2. Right-click **Databases**.
3. Select **Create > Database**.
4. Enter `crop_recommendation` as the database name.
5. Save.

The application creates the `recommendations` table automatically on startup.
`create_all()` creates missing tables; it does not create the PostgreSQL database
itself or automatically migrate changed table structures.

## 4. Configure the .env file

The project root contains `.env` and `.env.example`.

Edit `.env` and replace `YOUR_POSTGRES_PASSWORD` with your PostgreSQL password:

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/crop_recommendation
```

If your password contains special URL characters such as `@`, `#`, `/` or `:`,
URL-encode those characters. Never commit `.env` to Git.

`database.py` loads the project-root `.env` using `python-dotenv`. An environment
variable already set in the operating system takes precedence over `.env`.
In PowerShell, inspect the current value with `$env:DATABASE_URL`. To remove a
stale value from the current terminal session, run `Remove-Item Env:DATABASE_URL`
and restart the application.

## 5. Create a virtual environment on Windows

Open PowerShell in the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If activation is blocked for this terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 6. Train the model

The ZIP includes a trained model and metrics. If you change the dataset or want to
retrain, run:

```powershell
python train_model.py
```

This generates `artifacts/crop_model.joblib`, `model_metrics.json` and
`confusion_matrix.png`.

## 7. Start the backend

Make sure PostgreSQL is running, the database exists, and `.env` has the correct URL.

```powershell
python -m uvicorn app.main:app --reload
```

Open:
- Website: http://127.0.0.1:8000/
- Swagger API docs: http://127.0.0.1:8000/docs
- Health and PostgreSQL check: http://127.0.0.1:8000/api/health
- History: http://127.0.0.1:8000/api/history
- Total history count: http://127.0.0.1:8000/api/history/count
- Model metrics: http://127.0.0.1:8000/api/metrics

## 8. History retention and pagination

The application does not delete recommendation records by age. Each successful
prediction is committed to PostgreSQL. Restarting the FastAPI process does not
delete PostgreSQL rows.

The UI displays the latest 100 records. The API supports pagination:
- `/api/history?limit=100&offset=0` gets the first 100 newest records.
- `/api/history?limit=100&offset=100` gets the next 100.
- `/api/history/count` returns the total stored record count.

If history appears to disappear, check that the application is connecting to the
same PostgreSQL server and database each time, and that the PostgreSQL data volume
is persistent. Also check whether a different `DATABASE_URL` is set outside `.env`.

## 9. Migrate the existing SQLite history

The original uploaded project contained a local SQLite file with five recommendation
records. A copy is preserved in `backups/crop_recommendations.db`. These rows are
separate from PostgreSQL and are not copied automatically.

To preserve them:
1. Configure `.env`, create the PostgreSQL database and install requirements.
2. Keep `backups/crop_recommendations.db` unchanged; make a separate backup if desired.
3. Run:

```powershell
python scripts/migrate_sqlite_to_postgres.py
```

The migration script creates the PostgreSQL table if needed, inserts records with
their original IDs, skips IDs already present, and synchronizes the PostgreSQL ID
sequence. It does not delete or modify the SQLite backup. You can run it again safely:
already-migrated IDs will be skipped.

## 10. API example

POST `/api/predict`:

```json
{
  "N": 90,
  "P": 42,
  "K": 43,
  "temperature": 20.8,
  "humidity": 82,
  "ph": 6.5,
  "rainfall": 202.9
}
```

The API validates the input, predicts the crop, stores the input and prediction,
and returns the result.

## 11. Important notes

- The Random Forest model is loaded once and reused by the API process.
- The model was trained using the included tabular crop dataset.
- A model prediction is decision support, not a guarantee of agricultural success.
- `Base.metadata.create_all()` is suitable for initial table creation. Use database
  migrations (for example Alembic) when changing an existing production schema.
