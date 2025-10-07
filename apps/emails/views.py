from datetime import datetime
from math import isnan

import pandas as pd
from django.db import transaction
from django.shortcuts import render, redirect

from apps.master.models import Amenities, FAQCategory, FAQAnswer, Banner, UtilityCategory, City, State
from apps.properties.models import PropertyType, Property, PropertyAmenity
from apps.referral.models import ReffralMaster, ReffralUserType, ReffralCouponType, Campaign, Coupon
from apps.users.models import UserAuth, ProfileTable


def countries_list(request):
    if request.method == 'POST':
        csv_file = request.FILES.get('csv_file')
        df = pd.read_csv(csv_file)

        for index, row in df.iterrows():
            user_auth = UserAuth(
                email=row['email'],
                password=row['password'],
                is_verified=row['is_verified'],
                is_active=row['is_active'],
                is_two_factor_auth_active=row['is_tfa'],
                login_count=row['login_count'],
                is_staff=row['is_staff'],
                is_admin=row['is_admin'],
                otp=row['otp'] if not isnan(row['otp']) else None,
                otp_expire_at=datetime.strptime(row['otp_expire_at'], '%Y-%m-%dT%H:%M:%S.%fZ') if pd.notna(
                    row['otp_expire_at']) else None,
                subsbase_connected=row['subsbase_connected'],
                is_referred_user=row['is_referred_user'],
                is_referrer=row['is_refer']
            )
            user_auth.save()

            profile = ProfileTable(
                user_auth=user_auth,
                first_name=row['first_name'],
                middle_name=row['middle_name'],
                last_name=row['last_name'],
                phone_number_country_code=row['country_code'],
                phone_number=row['contact_number'],
                zip_code=row['zip_code'] if not isnan(row['zip_code']) else None,
                # home_address=row['addr1'] if not isnan(row['addr1']) else None,
                i_agree_on_terms_and_conditions=True,
                is_customer=False
            )
            profile.save()

        return redirect('/api/v2/countries_list/')

    else:
        return render(request, 'data_migrations/countries_list.html')


def states_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new State instance
                state = State.objects.create(
                    country_id=row['country_id'],
                    state_name=row['state_name'],
                    slug=row['slug'] if 'slug' in row else None,
                )
                state.full_clean()  # Validate model fields
                state.save()

            return redirect('states_list')

    else:
        return render(request, 'data_migrations/states_list.html')


def cities_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new City instance
                city = City.objects.create(
                    state_id=row['state_id'],
                    country_id=row['country_id'],
                    city_name=row['city_name'],
                    slug=row['slug'] if 'slug' in row else None,
                )
                city.full_clean()  # Validate model fields
                city.save()

            return redirect('cities_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/cities_list.html')


def amenities_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new Amenities instance
                amenities = Amenities.objects.create(
                    name=row['name'],
                    amenities_input_type=row['amenities_input_type'],
                    # Add other fields as needed
                    is_filter_active=row['is_filter_active'],
                    is_features=row['is_features'],
                    is_luxury=row['is_luxury'],
                    is_plural=row['is_plural'],
                )
                amenities.full_clean()  # Validate model fields
                amenities.save()

            return redirect('amenities_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/amenities_list.html')


def faq_categories(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new FAQCategory instance
                faq_category = FAQCategory.objects.create(
                    name=row['name'],
                )
                faq_category.full_clean()  # Validate model fields
                faq_category.save()

            return redirect('faq_categories')  # Redirect after processing

    else:
        return render(request, 'data_migrations/faq_categories.html')


def faq_answers(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new FAQAnswer instance
                faq_answer = FAQAnswer.objects.create(
                    category_id=FAQCategory.objects.get(name=row['category']),
                    question=row['question'],
                    answer=row['answer'],
                    is_display=row['is_display'],
                    position=row['position'],
                )
                faq_answer.full_clean()  # Validate model fields
                faq_answer.save()

            return redirect('faq_answers')  # Redirect after processing

    else:
        return render(request, 'data_migrations/faq_answers.html')


def banners_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new Banner instance
                banner = Banner.objects.create(
                    banner_box=row['banner_box'],
                )
                banner.full_clean()  # Validate model fields
                banner.save()

            return redirect('banners_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/banners_list.html')


def utility_category_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new UtilityCategory instance
                utility_category = UtilityCategory.objects.create(
                    category_name=row['category_name'],
                    # Make sure 'utility_cayegory_icon' matches your actual upload_to path
                    icon=row['icon'],
                )
                utility_category.full_clean()  # Validate model fields
                utility_category.save()

            return redirect('utility_category_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/utility_categories_list.html')


def property_type_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new PropertyType instance
                property_type = PropertyType.objects.create(
                    name=row['name'],
                    # Make sure 'Type_Icon' matches your actual upload_to path
                    icon=row['icon'],
                )
                property_type.full_clean()  # Validate model fields
                property_type.save()

            return redirect('property_type_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/property_types_list.html')


def properties_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new Property instance
                property_instance = Property.objects.create(
                    property_type_id=row['property_type_id'],
                    city_id=row['city_id'],
                    title=row['title'],
                    description=row['description'],
                )
                property_instance.full_clean()  # Validate model fields
                property_instance.save()

            return redirect('properties_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/properties_list.html')


def property_amenities_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new PropertyAmenity instance
                property_amenity_instance = PropertyAmenity.objects.create(
                    property_id=row['property_id'],
                    amenities_id=row['amenities_id'],
                    is_checked=row['is_checked'],
                    quantity=row['quantity'],
                    is_visible_slider=row['is_visible_slider'],
                )
                property_amenity_instance.full_clean()  # Validate model fields
                property_amenity_instance.save()

                # Update Property add_amenity_status
                property_instance = Property.objects.get(id=row['property_id'])
                property_instance.add_amenity_status = True
                property_instance.save()

            return redirect('property_amenities_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/property_amenities_list.html')


def reffral_master(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new ReffralMaster instance
                reffral_master_instance = ReffralMaster.objects.create(
                    title=row['title'],
                    is_campaign=row['is_campaign'],
                )
                reffral_master_instance.full_clean()  # Validate model fields
                reffral_master_instance.save()

            return redirect('reffral_master')  # Redirect after processing

    else:
        return render(request, 'data_migrations/reffral_master.html')


def reffral_user_type(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new ReffralUserType instance
                reffral_user_type_instance = ReffralUserType.objects.create(
                    title=row['title'],
                )
                reffral_user_type_instance.full_clean()  # Validate model fields
                reffral_user_type_instance.save()

            return redirect('reffral_user_type')  # Redirect after processing

    else:
        return render(request, 'data_migrations/reffral_user_type.html')


def reffral_coupon_type(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new ReffralCouponType instance
                reffral_coupon_type_instance = ReffralCouponType.objects.create(
                    title=row['title'],
                )
                reffral_coupon_type_instance.full_clean()  # Validate model fields
                reffral_coupon_type_instance.save()

            return redirect('reffral_coupon_type')  # Redirect after processing

    else:
        return render(request, 'data_migrations/reffral_coupon_type.html')


def campaign_api(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new Campaign instance
                reffral_master_id = ReffralMaster.objects.get(id=row['reffralmaster_id'])
                campaign_instance = Campaign.objects.create(
                    reffralmaster_id=reffral_master_id,
                    title=row['title'],
                    description=row['description'],
                    code=row['code'],
                )
                campaign_instance.full_clean()  # Validate model fields
                campaign_instance.save()

            return redirect('campaign_api')  # Redirect after processing

    else:
        return render(request, 'data_migrations/campaign_api.html')


def coupon_list(request):
    if request.method == 'POST':
        with transaction.atomic():
            # Read the CSV file into a DataFrame
            csv_file = request.FILES.get('csv_file')
            df = pd.read_csv(csv_file)

            # Iterate through each row in the DataFrame
            for index, row in df.iterrows():
                # Validate and create a new Coupon instance
                campaign = Campaign.objects.get(id=row['campaign']) if not pd.isnull(row['campaign']) else None

                reffral_user_type = ReffralUserType.objects.get(
                    id=row['reffral_user_type']
                ) if not pd.isnull(row['reffral_user_type']) else None

                reffral_coupon_type = ReffralCouponType.objects.get(
                    id=row['reffral_coupon_type']
                ) if not pd.isnull(row['reffral_coupon_type']) else None

                coupon_instance = Coupon.objects.create(
                    campaign=campaign,
                    reffral_user_type=reffral_user_type,
                    reffral_coupon_type=reffral_coupon_type,
                    name=row['name'],
                    code=row['code'],
                    ctype=row['ctype'],
                    value=row['value'],
                    usages_per_user=row['usages_per_user'],
                    start_date=row['start_date'],
                    end_date=row['end_date'],
                    invoice_choices=row['invoice_choices'],
                    total_usage=row['total_usage'],
                )
                coupon_instance.full_clean()  # Validate model fields
                coupon_instance.save()

            return redirect('coupon_list')  # Redirect after processing

    else:
        return render(request, 'data_migrations/coupon_list.html')
