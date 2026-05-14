Requirements to run with the database link:

-pip install django requests

then download the dataset from:

https://www.kaggle.com/datasets/davidcariboo/player-scores

and place the CSV files inside PitchView/data/

then:

-cd PitchView
-python manage.py import_csv

then:

-python manage.py runserver

Requirements to update live data:

-python manage.py sync_live