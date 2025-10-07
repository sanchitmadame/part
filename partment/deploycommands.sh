#!/bin/bash
cd /home/django/project_root_new
. /home/django/project_root_new/myprojectenv_new/bin/activate
# cd /home/django/project_root_new/
pip3 install -r requirements.txt
./migrate.sh