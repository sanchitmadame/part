#from apps.properties.models import *
from .models import *

#from apps.booking.models import *

#import pandas as pd
import csv


import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "partment.settings")

#excel_data = pd.read_excel('')

# for index, row in excel_data.iterrows():
#     Property.objects.create(field1=row['Column1'], field2=row['Column2'])

csv_file_path = r'C:\Users\HP\Desktop\LeoCoders\partment_production_booking.csv'

with open(csv_file_path, 'r') as file:
    reader = csv.DictReader(file)
    for row in reader:
        Property.objects.create(
            field1=row['field1'],
            field2=int(row['field2']),
            
        )