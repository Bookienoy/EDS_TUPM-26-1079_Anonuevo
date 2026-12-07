# CardioAnalytics — BIO-01
Anonuevo, Arson Suiven T. | TUPM-26-1079 | BSECE-1C

Developed from the reconstructed Activity 10 Flask foundation and extended into a statistical research and interactive visualization application. The selected dataset and unique research filter have been approved by the instructor.

## Windows setup
Open this folder in VS Code. In its terminal run:
```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```
Open [Access CardioAnalytics](http://127.0.0.1:5000/) and register an account. SQLite initializes automatically. Set SECRET_KEY in your environment for persistent sessions; otherwise a random key is generated on each start. Do not publish the account database or secret.

## Data
Use your downloaded subject-info.csv and test_measure.csv in data/. Source: https://physionet.org/content/treadmill-exercise-cardioresp/1.0.1/ . Review the provider license before redistribution. Raw and participant-level cleaned data are excluded from this archive. Age 20 to under 30; final return to 5 km/h; 60 seconds of valid recovery; one eligible test per participant (lexicographically first test ID). HR in bpm, speed km/h, time seconds. Run Analysis on dashboard or `python -m analysis.pipeline` to regenerate all exports. Play/Pause in each embedded Plotly animation. No internet required for animation playback.

## Limitations
Speed-based onset proxy; active recovery; observational comparisons; no diagnosis. The original Activity 10 source was unavailable. Flask dependencies were unavailable in the authoring environment, so end-to-end authentication and browser playback still require local verification. The analysis outputs are precomputed; regenerate locally after adding CSVs. Dependency versions for analysis libraries are recorded separately if available.

## Final Project Deliverables

- [IEEE Research Paper (PDF)](Anonuevo_TUPM-26-1079_IEEE_Paper.pdf)
- [Complete Application (ZIP)][def]

[def]: EDS_TUPM-26-1079_Anonuevo.zip