import calendar
import datetime
from datetime import date, timedelta
import numpy as np
import pandas as pd
from calendar import month_name
from apps.landlord.utils.hostfully_utils import HostfullyUtils
from apps.accounts.models import User
from decimal import Decimal
from collections import defaultdict
from apps.landlord.utils.property_performance_calculations import (generate_full_performance_report,generate_full_performance_report_of_year,generate_month_revenue_report_of_year,run_performance_analysis)

class CommonsHelper:

    @classmethod
    def get_property_performance_data(cls, month: int, year: int, user_properties: pd.DataFrame, email: str):

        final_data = {
            'monthly_revenue': 0.0, 'monthly_revenue_percent': 0.0,
            'average_daily_rate': 0.0, 'average_daily_rate_percent': 0.0,
            'occupancy_rate': 0.0, 'occupancy_rate_percent': 0.0,
            'total_bookings': 0, 'my_bookings': 0, 'others_bookings': 0,
            'partment_fees': 0,
            '_extra': {}
        }

        if user_properties.empty:
            return final_data

        # get all orders
        
        orders = HostfullyUtils.get_orders(property_uid_list=user_properties.uid.to_list(), with_leads_data=True)
        orders = orders.merge(user_properties, left_on='lead_propertyUid', right_on='owner__propertyUid', how='left')
        # print(orders.to_json(orient='records'))
        st = datetime.datetime.now()

        try:
            if month == 1:
                prev_month, prev_year = 12, year - 1
            else:
                prev_month, prev_year = month - 1, year

            start_date, end_date = f'{year}-{month}-1', f'{year}-{month}-{calendar.monthrange(year, month)[1]}'
            prev_start_date, prev_end_date = f'{prev_year}-{prev_month}-1', f'{prev_year}-{prev_month}-{calendar.monthrange(prev_year, prev_month)[1]}'

            # filtering given month orders
            curr_orders = orders[
                (orders['lead_checkInLocalDateTime'] >= start_date) &
                (orders['lead_checkInLocalDateTime'] <= end_date) &
                (orders['lead_status'].isin(['BOOKED', 'CLOSED'])) &
                (orders['lead_type'].isin(['BOOKING']))
            ]

            curr_ser_email = curr_orders['lead_guestInformation'].apply(pd.Series)
            if curr_ser_email.empty:
                curr_orders['email'] = ''
            else:
                curr_orders = pd.concat([curr_orders, curr_ser_email['email']], axis=1)

            curr_orders['email'] = curr_orders['email'].str.lower()
            curr_orders.reset_index(drop=True, inplace=True)

            # finding previous month (of given month) orders
            prev_orders = orders[
                (orders['lead_checkInLocalDateTime'] >= prev_start_date) &
                (orders['lead_checkInLocalDateTime'] <= prev_end_date) &
                (orders['lead_status'].isin(['BOOKED', 'CLOSED'])) &
                (orders['lead_type'].isin(['BOOKING']))
            ]
            prev_ser_email = prev_orders['lead_guestInformation'].apply(pd.Series)
            if prev_ser_email.empty:
                prev_orders['email'] = ''
            else:
                prev_orders = pd.concat([prev_orders, prev_ser_email['email']], axis=1)

            prev_orders['email'] = prev_orders['email'].str.lower()
            prev_orders.reset_index(drop=True, inplace=True)

            # splitting orders to my & others
            # ---------------------------------------------------------------
            my_curr_orders = curr_orders[curr_orders['email'] == email]
            my_curr_orders.reset_index(drop=True, inplace=True)

            others_curr_orders = curr_orders[curr_orders['email'] != email]
            others_curr_orders.reset_index(drop=True, inplace=True)

            my_prev_orders = prev_orders[prev_orders['email'] == email]
            my_prev_orders.reset_index(drop=True, inplace=True)

            others_prev_orders = prev_orders[prev_orders['email'] != email]
            others_prev_orders.reset_index(drop=True, inplace=True)
            # ---------------------------------------------------------------

            # total bookings of current month
            final_data['my_bookings'] = my_curr_orders.shape[0]
            final_data['others_bookings'] = others_curr_orders.shape[0]
            final_data['total_bookings'] = curr_orders.shape[0]

            # calculating partment fees
            try:
                cmr_d = {}
                for _, rec in curr_orders.iterrows():
                    # print(rec['totalAmount'])
                    if rec.lead_propertyUid not in cmr_d:
                        cmr_d[rec.lead_propertyUid] = {
                            'total_revenue': 0.0,
                            'commission_rate': rec.owner__agencyCommissionRate
                        }
                    cmr_d[rec.lead_propertyUid]['total_revenue'] += rec['totalAmount']

                for k, v in cmr_d.items():
                    total_revenue, commission_rate = v['total_revenue'], v['commission_rate']
                    commission = (commission_rate / 100) * total_revenue
                    final_data['partment_fees'] += commission

                final_data['partment_fees'] = float('%.2f' % final_data['partment_fees'])
            except Exception as e:
                print('Exception at get_revenue_for_month(): partment_fees: ', e)

            # calculating current month revenue...
            # monthly_revenue = sum of all rent_net_prices for given month
            try:
                # print(curr_orders.to_json(orient='records'))
                json_curr_orders = curr_orders.to_dict(orient='records')
                #check check in and check out in month and calculate number of stay
                final_data['monthly_revenue'] = sum([int(i['totalAmount']) for i in json_curr_orders])
                final_data['monthly_revenue'] = float('%.2f' % final_data['monthly_revenue'])
                curr_orders = pd.DataFrame(json_curr_orders)

            except Exception as e:
                print('Exception at get_revenue_for_month(): monthly_revenue: ', e)

            # calculating monthly revenue percentage....
            # formula: monthly_revenue_percent = ((curr_month_revenue - prev_month_revenue) / prev_month_revenue) * 100
            try:
                
                json_prev_orders = prev_orders.to_dict(orient='records')
                prev_month_revenue = sum([int(i['totalAmount']) for i in json_prev_orders])

                final_data['monthly_revenue_percent'] = ((final_data['monthly_revenue'] - prev_month_revenue) / prev_month_revenue) * 100
                final_data['monthly_revenue_percent'] = float('%.2f' % final_data['monthly_revenue_percent'])
                prev_orders = pd.DataFrame(json_prev_orders)
            except (ZeroDivisionError, Exception) as e:
                print('Exception at get_revenue_for_month(): monthly_revenue_percent: ', e)

            # calculating: Average Daily Rate
            # formula: average_daily_rate = total revenues of the month /number of bookings of that month
            try:
                others_nights = sum([len(i['rentBreakdowns']) for i in others_curr_orders['rent']])
                my_nights = sum([len(i['rentBreakdowns']) for i in my_curr_orders['rent']])
                no_of_nights = others_nights - my_nights
                final_data['average_daily_rate'] = final_data['monthly_revenue'] / no_of_nights
                final_data['average_daily_rate'] = float('%.2f' % final_data['average_daily_rate'])
                final_data['_extra'].update({'my_curr_nights': my_nights, 'others_curr_nights': others_nights})
            except (ZeroDivisionError, Exception) as e:
                print('Exception at get_revenue_for_month(): average_daily_rate: ', e)

            # calculating Average Daily Rate Percentage
            # formula: average_daily_rate_percentage =
            # ((average_daily_rate - average_daily_rate_of_prev_month) / average_daily_rate_of_prev_month) * 100
            try:
                json_prev_orders = prev_orders.to_dict(orient='records')
                prev_monthly_revenue = sum([int(i['totalAmount']) for i in json_prev_orders])
                prev_orders = pd.DataFrame(json_prev_orders)
                prev_others_nights = sum([len(i['rentBreakdowns']) for i in others_prev_orders['rent']])
                prev_my_nights = sum([len(i['rentBreakdowns']) for i in my_prev_orders['rent']])
                prev_no_of_nights = prev_others_nights - prev_my_nights
                prev_average_daily_rate = prev_monthly_revenue / prev_no_of_nights
                final_data['average_daily_rate_percent'] = ((final_data['average_daily_rate'] - prev_average_daily_rate) / prev_average_daily_rate) * 100
                final_data['average_daily_rate_percent'] = float('%.2f' % final_data['average_daily_rate_percent'])
                final_data['_extra'].update({'my_prev_nights': prev_my_nights, 'others_prev_nights': prev_others_nights})
            except (ZeroDivisionError, Exception) as e:
                print('Exception at get_revenue_for_month(): average_daily_rate_percent: ', e)

            # calculating: Occupancy Rate
            # OLD: occupancy_rate = booked nights of a specific month / number of days of that month
            # NEW: occupancy_rate = BookedNight/ AvailableNights ( AvailableNights = AllBookingNights - SelfLandlordBooking)

            try:
                num_of_days = int(end_date.split('-')[-1])

                # multiplying number-of-days by number-of-properties
                num_of_days = num_of_days * user_properties.shape[0] if user_properties.shape[0] > 1 else num_of_days

                my_curr_booked_nights = sum([len(i['rentBreakdowns']) for i in my_curr_orders['rent']])
                others_curr_booked_nights = sum([len(i['rentBreakdowns']) for i in others_curr_orders['rent']])

                curr_booked_nights = others_curr_booked_nights  # + my_curr_booked_nights
                curr_available_nights = num_of_days - my_curr_booked_nights
                final_data['occupancy_rate'] = (curr_booked_nights / curr_available_nights) * 100
                final_data['occupancy_rate'] = float('%.2f' % final_data['occupancy_rate'])
            except (ZeroDivisionError, Exception) as e:
                print('Exception at get_revenue_for_month(): occupancy_rate: ', e)

            # calculating: Occupancy Rate Percentage
            # formula: occupancy_rate_percent =
            # ((occupancy_rate - occupancy_rate_of_prev_month) / occupancy_rate_of_prev_month) * 100
            try:
                prev_num_of_days = int(prev_end_date.split('-')[-1])

                # multiplying number-of-days by number-of-properties
                prev_num_of_days = prev_num_of_days * user_properties.shape[0] if user_properties.shape[0] > 1 else prev_num_of_days

                my_prev_booked_nights = sum([len(i['rentBreakdowns']) for i in my_prev_orders['rent']])
                others_prev_booked_nights = sum([len(i['rentBreakdowns']) for i in others_prev_orders['rent']])
                prev_booked_nights = others_prev_booked_nights  # + my_prev_booked_nights
                prev_available_nights = prev_num_of_days - my_prev_booked_nights
                prev_occupancy_rate = (prev_booked_nights / prev_available_nights) * 100

                final_data['occupancy_rate_percent'] = ((final_data['occupancy_rate'] - prev_occupancy_rate) / prev_occupancy_rate) * 100
                final_data['occupancy_rate_percent'] = float('%.2f' % final_data['occupancy_rate_percent'])
            except (ZeroDivisionError, Exception) as e:
                print('Exception at get_revenue_for_month(): occupancy_rate_percent: ', e)

        except Exception as e:
            print('Exception at: get_property_performance_data(): ', e)

        et = datetime.datetime.now()
        
        print(f'get_property_performance_data(): {(et - st).total_seconds()} sec(s) time required')
        
        
        return final_data


class LandlordDashboardHelper:

    MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

    @classmethod
    def get_property_performance(cls, email: str, month: int, year: int) -> dict:
        resp_payload = {'status_code': 200, 'data': None, 'error': None}
        user_properties: pd.DataFrame = HostfullyUtils.get_properties_by_owner(email=email)
        # print(user_properties)
        revenue = 0.0
        occupancy = 0.0
        adr = 0.0
        pre_revenue = 0.0
        pre_occupancy = 0.0
        pre_adr = 0.0
        current_date = date(year, month, 1)

        # Compute previous month
        if month == 1:
            previous_date = date(year - 1, 12, 1)
        else:
            previous_date = date(year, month - 1, 1)


        previous_month = previous_date.strftime("%Y-%m")
        current_month = current_date.strftime("%Y-%m")
        SCOPE = 'custom_list'
        TIME_PERIOD = 'year'
        TARGET_UID = "" 
        TARGET_PROPERTY_LIST = user_properties.uid.to_list()

        TARGET_YEAR = year
        TARGET_MONTH = 5 # Used only if TIME_PERIOD = 'month'

        # 5. Set Calculation Models
        #    - Used if TIME_PERIOD = 'month'. Options: ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based', 'all']
        CALCULATION_MODELS = ['checkin_based']
        #    - Used if TIME_PERIOD = 'year'. Options: 'checkin_based', 'checkout_based', etc. (a single model)
        ATTRIBUTION_MODEL_FOR_ANNUAL = 'checkin_based'

        # previous_month_report = generate_full_performance_report(property_uid, previous_month_year, previous_month)
        # print("previous_month_report",previous_month_report)
        # adding  occupancy, adr, total revenue of passing month
        # report = generate_full_performance_report(property_uid, year, month)
        report = run_performance_analysis(
                
                year=TARGET_YEAR,
                scope=SCOPE,
                time_period=TIME_PERIOD,
                target_uid=TARGET_UID,
                target_month=TARGET_MONTH,
                target_property_list=TARGET_PROPERTY_LIST,
                calculation_models=CALCULATION_MODELS,
                annual_attribution_model=ATTRIBUTION_MODEL_FOR_ANNUAL
            )
        # print(report)
        data = {
            "total_properties": 0,
            "total_bookings": 0,
            "my_bookings": 0,
            "others_bookings": 0,
            "total_monthly_revenue": {"amount": 0.0, "percent": 0.0},
            "average_daily_rate": {"amount": 0.0, "percent": 0.0},
            "occupancy_rate": {"amount": 0.0, "percent": 0.0},
            "partment_fees": 0.0,
            "_extra": {}
        }
        try:
            target_month = current_month
            prev_month = previous_month
            # print(target_month)
            total_revenue = total_prev_revenue = 0.0
            total_adr = total_pre_adr = 0.0
            total_occupancy = total_pre_occupancy = 0.0
            count = pre_count = 0

            by_property = report.get('by_property_breakdown', {})
            
            for prop_uid, prop_data in by_property.items():
                monthly_data = prop_data.get("monthly_breakdowns", {})

                # ---- Target month ----
                month_data = monthly_data.get(target_month)
                if month_data:
                    checkin_based = month_data.get("checkin_based_attribution", {})
                    financials = checkin_based.get("financial_summary", {})
                    metrics = checkin_based.get("operational_metrics", {})

                    revenue = float(financials.get("c_pm_gross_income", Decimal('0')))
                    adr = float(metrics.get("adr", Decimal('0')))
                    occupancy = float(metrics.get("occupancy_rate", Decimal('0')))

                    total_revenue += revenue
                    total_adr += adr
                    total_occupancy += occupancy
                    count += 1

                # ---- Previous month ----
                prev_month_data = monthly_data.get(prev_month)
                if prev_month_data:
                    checkin_based_prev = prev_month_data.get("checkin_based_attribution", {})
                    financials_prev = checkin_based_prev.get("financial_summary", {})
                    metrics_prev = checkin_based_prev.get("operational_metrics", {})

                    pre_revenue = float(financials_prev.get("c_pm_gross_income", Decimal('0')))
                    pre_adr = float(metrics_prev.get("adr", Decimal('0')))
                    pre_occupancy = float(metrics_prev.get("occupancy_rate", Decimal('0')))

                    total_prev_revenue += pre_revenue
                    total_pre_adr += pre_adr
                    total_pre_occupancy += pre_occupancy
                    pre_count += 1

            # Calculate averages
            average_adr = total_adr / count if count else 0
            average_occupancy = total_occupancy / count if count else 0

            average_pre_adr = total_pre_adr / pre_count if pre_count else 0
            average_pre_occupancy = total_pre_occupancy / pre_count if pre_count else 0

            # Percentage changes
            monthly_revenue_percent = ((total_revenue - total_prev_revenue) / total_prev_revenue * 100) if total_prev_revenue else 0
            average_daily_rate_percent = ((average_adr - average_pre_adr) / average_pre_adr * 100) if average_pre_adr else 0
            occupancy_rate_percent = ((average_occupancy - average_pre_occupancy) / average_pre_occupancy * 100) if average_pre_occupancy else 0

            # Assign to output
            data['total_properties'] = user_properties.shape[0]
            data['total_monthly_revenue']['amount'] = total_revenue
            data['total_monthly_revenue']['percent'] = monthly_revenue_percent

            data['average_daily_rate']['amount'] = average_adr
            data['average_daily_rate']['percent'] = average_daily_rate_percent

            data['occupancy_rate']['amount'] = average_occupancy
            data['occupancy_rate']['percent'] = occupancy_rate_percent

        except Exception as e:
            resp_payload['error'] = str(e)
            resp_payload['status_code'] = 400

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_upcoming_monthly_payout(cls, month: int, year: int, email: str, property_uid: str = None):
        response_payload = {'status_code': 200, 'data': None, 'error': None}

        data = {
            "upcomming_monthly_payout": {"amount": 0, "date": '', "last_sync": ''},
            "total_monthly_revenue": 0,
            "operating_expenses": 0,
            "_extra": {}
        }
        try:
            

            # start_date = f'{year}-{month}-1'
            # end_date = f'{year}-{month}-{calendar.monthrange(year, month)[1]}'

            # user_properties: pd.DataFrame = HostfullyUtils.get_properties_by_owner(email=email)
            # if property_uid:
            #     user_properties = user_properties[user_properties['uid'] == property_uid]

            # orders = HostfullyUtils.get_orders(property_uid_list=user_properties['uid'].to_list(), with_leads_data=True)
            # orders = orders.merge(user_properties, left_on='lead_propertyUid', right_on='owner__propertyUid', how='left')

            # filtered_orders = orders[
            #     (orders['lead_checkInLocalDateTime'] > start_date) &
            #     (orders['lead_checkInLocalDateTime'] <= end_date) &
            #     (orders['lead_status'].isin(['BOOKED', 'CLOSED'])) &
            #     (orders['lead_type'].isin(['BOOKING']))
            # ]

            # # upcoming_monthly_payout = sum([i['rentNetPrice'] for i in filtered_orders['rent']])
            # # upcoming_monthly_payout = float('%.2f' % upcoming_monthly_payout)
            # temp_1 = {}
            # for _, i in filtered_orders.iterrows():
            #     if i['lead_propertyUid'] not in temp_1:
            #         temp_1[i['lead_propertyUid']] = {'totalAmount': [], 'agencyCommissionRate': i['owner__agencyCommissionRate']}

            #     temp_1[i['lead_propertyUid']]['totalAmount'].append(i['totalAmount'])

            # data['_extra'] = [{
            #     'prop_id': k, 'total_revenue': sum(v['totalAmount']), 'commission': v['agencyCommissionRate']
            # } for k, v in temp_1.items()]

            # monthly_revenue, partment_fees = 0, 0

            # for k, v in temp_1.items():
            #     total_rent = sum(v['totalAmount'])

            #     data['total_monthly_revenue'] += total_rent

            #     if v['agencyCommissionRate']:
            #         commission = (v['agencyCommissionRate'] / 100) * total_rent

            #         # monthly_revenue = revenue - agency_commission
            #         total_rent = total_rent - commission

            #         partment_fees += commission

            #     monthly_revenue += total_rent

            # upcoming_monthly_payout = float('%.2f' % monthly_revenue)
            # partment_fees = float('%.2f' % partment_fees)
            user_properties: pd.DataFrame = HostfullyUtils.get_properties_by_owner(email=email)
            SCOPE = 'custom_list'
            TIME_PERIOD = 'year'
            TARGET_UID = "" 
            TARGET_PROPERTY_LIST = user_properties.uid.to_list()

            TARGET_YEAR = year
            TARGET_MONTH = 5 # Used only if TIME_PERIOD = 'month'

            # 5. Set Calculation Models
            #    - Used if TIME_PERIOD = 'month'. Options: ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based', 'all']
            CALCULATION_MODELS = ['checkin_based']
            #    - Used if TIME_PERIOD = 'year'. Options: 'checkin_based', 'checkout_based', etc. (a single model)
            ATTRIBUTION_MODEL_FOR_ANNUAL = 'checkin_based'

            # previous_month_report = generate_full_performance_report(property_uid, previous_month_year, previous_month)
            # print("previous_month_report",previous_month_report)
            # adding  occupancy, adr, total revenue of passing month
            # report = generate_full_performance_report(property_uid, year, month)
            report = run_performance_analysis(
                    
                    year=TARGET_YEAR,
                    scope=SCOPE,
                    time_period=TIME_PERIOD,
                    target_uid=TARGET_UID,
                    target_month=TARGET_MONTH,
                    target_property_list=TARGET_PROPERTY_LIST,
                    calculation_models=CALCULATION_MODELS,
                    annual_attribution_model=ATTRIBUTION_MODEL_FOR_ANNUAL
                )
            last_sync_date = datetime.datetime.today().strftime('%d %B %Y')
            next_month_mid_date = f'{year}-{(month + 1)}-14'
            current_date = date(year, month, 1)

            # Compute previous month
            if month == 1:
                previous_date = date(year - 1, 12, 1)
            else:
                previous_date = date(year, month - 1, 1)


            previous_month = previous_date.strftime("%Y-%m")
            current_month = current_date.strftime("%Y-%m")
            target_month = current_month
            prev_month = previous_month

            # Initialize totals
            total_revenue  = 0.0
            total_host_payout = 0.0
            

            by_property = report.get('by_property_breakdown', {})
            
            for prop_uid, prop_data in by_property.items():
                monthly_data = prop_data.get("monthly_breakdowns", {})

                # ---- Target month ----
                month_data = monthly_data.get(target_month)
                if month_data:
                    checkin_based = month_data.get("checkin_based_attribution", {})
                    financials = checkin_based.get("financial_summary", {})
                    metrics = checkin_based.get("operational_metrics", {})

                    revenue = float(financials.get("c_pm_gross_income", Decimal('0')))
                    final_host_payout = float(financials.get("f_final_host_payout", Decimal('0')))

                    total_revenue += revenue
                    total_host_payout += final_host_payout
                   
            data['total_monthly_revenue'] = float('%.2f' % total_revenue)

            data['upcomming_monthly_payout'] = {
                "partment_fees": 0,
                "amount": total_host_payout,
                "date": next_month_mid_date,
                "last_sync": last_sync_date
            }

        except Exception as e:
            response_payload['error'] = str(e)
            response_payload['status_code'] = 400

        response_payload['data'] = data
        return response_payload

    @classmethod
    def get_monthly_payout_by_year(cls, email: str, year: int, minus_commission=True) -> dict:
        resp_payload = {'status_code': 200, 'data': None, 'error': None}
        month_totals = {month_name[m]: 0.0 for m in range(1, 13)}
        total = 0.0
        data = {i: 0 for i in LandlordDashboardHelper.MONTH_NAMES}
        data.update({'total': 0, 'year': year})

        try:
            user_properties = HostfullyUtils.get_properties_by_owner(email=email)

            # property_uid_list = user_properties['uid'].to_list()

            # orders = HostfullyUtils.get_orders(property_uid_list=property_uid_list, with_leads_data=True)
            # orders = orders.merge(user_properties, left_on='lead_propertyUid', right_on='owner__propertyUid', how='left')
            
            # print(prop_id)
            SCOPE = 'custom_list'
            TIME_PERIOD = 'year'
            TARGET_UID = "" 
            TARGET_PROPERTY_LIST = user_properties.uid.to_list()

            TARGET_YEAR = year
            TARGET_MONTH = 5 # Used only if TIME_PERIOD = 'month'

            # 5. Set Calculation Models
            #    - Used if TIME_PERIOD = 'month'. Options: ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based', 'all']
            CALCULATION_MODELS = ['checkin_based']
            #    - Used if TIME_PERIOD = 'year'. Options: 'checkin_based', 'checkout_based', etc. (a single model)
            ATTRIBUTION_MODEL_FOR_ANNUAL = 'checkin_based'

            # previous_month_report = generate_full_performance_report(property_uid, previous_month_year, previous_month)
            # print("previous_month_report",previous_month_report)
            # adding  occupancy, adr, total revenue of passing month
            # report = generate_full_performance_report(property_uid, year, month)
            report = run_performance_analysis(
                
                year=TARGET_YEAR,
                scope=SCOPE,
                time_period=TIME_PERIOD,
                target_uid=TARGET_UID,
                target_month=TARGET_MONTH,
                target_property_list=TARGET_PROPERTY_LIST,
                calculation_models=CALCULATION_MODELS,
                annual_attribution_model=ATTRIBUTION_MODEL_FOR_ANNUAL
            )
            # yearly_report = generate_full_performance_report_of_year(str(prop_id),int(year))
            # if not yearly_report:
            #     continue
            by_property = report.get("by_property_breakdown", {})
            for prop_uid, prop_data in by_property.items():
                monthly_data = prop_data.get("monthly_breakdowns", {})

                for month_key, value in monthly_data.items():
                    # Extract month index and label, e.g., "2025-04" -> 4 -> "April"
                    month_index = int(month_key.split("-")[1])
                    month_label = month_name[month_index]

                    # Get the final payout from nested structure
                    payout = (
                        value.get("checkin_based_attribution", {})
                            .get("financial_summary", {})
                            .get("f_final_host_payout", 0.0)
                    )

                    payout = float(payout)  # Convert Decimal to float if needed
                    month_totals[month_label] += payout
                    total += payout

                # print(bookings)
                # prop_data = get_prorata_data_of_year(bookings,int(year))
                # print(yearly_report)
            # start_date, end_date = f'{year}-01-01', f'{year}-12-31'
            
            # filtered_orders = orders[
            #     (orders['lead_checkInLocalDateTime'] >= start_date) &
            #     (orders['lead_checkInLocalDateTime'] <= end_date) &
            #     (orders['lead_status'].isin(['BOOKED', 'CLOSED'])) &
            #     (orders['lead_type'].isin(['BOOKING']))
            # ]
            # filtered_orders.reset_index(drop=True, inplace=True)
            # filtered_orders.loc[:, 'month_name'] = [r.month_name() if pd.notnull(r) else None for r in filtered_orders['lead_checkInLocalDateTime']]

            # temp = {}
            # for i, record in filtered_orders.iterrows():
            #     if record['owner__propertyUid'] not in temp:
            #         temp[record['owner__propertyUid']] = {
            #             'commission': record['owner__agencyCommissionRate'],
            #             'amounts': {i: 0 for i in LandlordDashboardHelper.MONTH_NAMES}
            #         }

            #     temp[record['owner__propertyUid']]['amounts'][record['month_name']] += record['totalAmount']

            # for k, v in temp.items():
            #     for month, amount in v['amounts'].items():
            #         if minus_commission:
            #             if v['commission']:
            #                 # commmission = (commission / 100) * amount
            #                 commission = (v['commission'] / 100) * amount
            #                 # monthly_revenue = revenue - agency_commission
            #                 amount = amount - commission
            #                 v['amounts'][month] = amount

            # for v in temp.values():
            #     for m, a in v['amounts'].items():
            #         data[m] += a
            #         data['total'] += a

        except Exception as e:
            resp_payload['error'] = str(e)
            resp_payload['status_code'] = 400
        month_totals["total"] = round(total, 6)
        month_totals["year"] = str(year)
        # print(month_totals)
        resp_payload['data'] = month_totals
        return resp_payload
    
    @classmethod
    def get_monthly_revenue_report_by_year(cls, email: str, year: int, minus_commission=True) -> dict:
        resp_payload = {'status_code': 200, 'data': None, 'error': None}
        month_totals = {month_name[m]: 0.0 for m in range(1, 13)}  # {'January': 0.0, ..., 'December': 0.0}
        total = 0.0

        try:
            user_properties = HostfullyUtils.get_properties_by_owner(email=email)
            property_uid_list = ["28058f32-3266-4481-a6ae-5c0c08c41ec5",]
            SCOPE = 'custom_list'

            TIME_PERIOD = 'year'
            TARGET_UID = "32f7cee3-336e-4cd5-a921-bf3911a57f39" 
           
            TARGET_PROPERTY_LIST = user_properties.uid.to_list()
            
            # 4. Set Time Period
            TARGET_YEAR = int(year)
            TARGET_MONTH = 5 # Used only if TIME_PERIOD = 'month'

            # 5. Set Calculation Models
            #    - Used if TIME_PERIOD = 'month'. Options: ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based', 'all']
            CALCULATION_MODELS = ['checkin_based']
            #    - Used if TIME_PERIOD = 'year'. Options: 'checkin_based', 'checkout_based', etc. (a single model)
            ATTRIBUTION_MODEL_FOR_ANNUAL = 'checkin_based'
            # ==========================
            
            
            report = run_performance_analysis(
                    year=TARGET_YEAR,
                    scope=SCOPE,
                    time_period=TIME_PERIOD,
                    target_uid=TARGET_UID,
                    target_month=TARGET_MONTH,
                    target_property_list=TARGET_PROPERTY_LIST,
                    calculation_models=CALCULATION_MODELS,
                    annual_attribution_model=ATTRIBUTION_MODEL_FOR_ANNUAL
                )
            
            # yearly_report = generate_month_revenue_report_of_year(str(prop_id), int(year))
            # print("Yearly report:", yearly_report)

            # if not report or report.get('status_code') != 200:
            #     continue

            # Loop through all properties and monthly breakdowns
            by_property = report.get("by_property_breakdown", {})
            for prop_data in by_property.values():
                monthly_data = prop_data.get("monthly_breakdowns", {})

                for month_key, value in monthly_data.items():
                    month_index = int(month_key.split("-")[1])
                    month_label = month_name[month_index]

                    income = (
                        value.get("checkin_based_attribution", {})
                            .get("financial_summary", {})
                            .get("c_pm_gross_income", 0.0)
                    )

                    month_totals[month_label] += float(income)
                    total += float(income)

            # Add Grand Total
            month_totals['Grand Total'] = round(total, 2)

            # Assign to response
            resp_payload['data'] = month_totals

        except Exception as e:
            resp_payload['error'] = str(e)
            resp_payload['status_code'] = 400

        # print("Final Response:", resp_payload)
        return resp_payload


    @classmethod
    def get_monthly_revenue_by_year(cls, email: str, year: int):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}

        # Initialize the monthly structure
        data = {
            month: {
                'total_revenue': 0.0,
                'operating_expenditure': 0
            } for month in LandlordDashboardHelper.MONTH_NAMES
        }
        data['total'] = 0.0  # To store the grand total

        try:
            resp = cls.get_monthly_revenue_report_by_year(email=email, year=year, minus_commission=False)
            # print(resp)

            if resp['status_code'] == 200 and resp.get('data'):
                for key, value in resp['data'].items():
                    if key in LandlordDashboardHelper.MONTH_NAMES:
                        data[key]['total_revenue'] = round(value, 2)
                        data['total'] += round(value, 2)

        except Exception as e:
            resp_payload['error'] = str(e)
            resp_payload['status_code'] = 400

        resp_payload['data'] = data
        return resp_payload


    @classmethod
    def get_top_rated_properties(cls, month: int, year: int) -> dict:
        resp_payload = {'status_code': 200, 'data': None, 'error': None}

        top_rated_properties = pd.DataFrame()

        try:
            start_date, end_date = f'{year}-{month}-1', f'{year}-{month}-{calendar.monthrange(year, month)[1]}'

            all_reviews = HostfullyUtils.get_reviews()

            filtered_reviews = all_reviews.loc[
                (all_reviews['date'] > start_date) & (all_reviews['date'] < end_date),
                ['date', 'source', 'rating', 'propertyUid']
            ]
            filtered_reviews_5 = filtered_reviews.loc[
                (filtered_reviews['source'].isin(['Hostfully'])) & (filtered_reviews['rating'] > 4),
                ['propertyUid', 'rating']
            ]

            filtered_reviews_10: pd.DataFrame = filtered_reviews.loc[
                (filtered_reviews['source'].isin([''])) & (filtered_reviews['rating'] > 9),
                ['propertyUid', 'rating']
            ]

            filtered_reviews = pd.concat([filtered_reviews_5, filtered_reviews_10], ignore_index=True)

            top_rated_properties_uids = set(filtered_reviews.propertyUid.to_list())

            if top_rated_properties_uids:
                all_properties = HostfullyUtils.get_all_properties()
                top_rated_properties = all_properties.loc[all_properties['uid'].isin(top_rated_properties_uids), ['uid', 'name', 'pictureLink']]
                top_rated_properties['rating'] = 0

                for i in top_rated_properties_uids:
                    rating = filtered_reviews.loc[filtered_reviews['propertyUid'] == i, 'rating'].to_list()
                    rating = rating[0] if rating else 0
                    top_rated_properties.loc[top_rated_properties['uid'] == i, 'rating'] = rating
        except Exception as e:
            resp_payload['error'] = str(e)
            resp_payload['status_code'] = 400

        top_rated_properties.rename(columns={"uid": "uid", "name": "property_name", "pictureLink": "property_image_url"}, inplace=True)
        resp_payload['data'] = list(top_rated_properties.transpose().to_dict().values())
        return resp_payload


class UnitPerformanceHelper:
    MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

    @classmethod
    def get_property_performance(cls, property_uid, month, year, email):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}
        revenue = 0.0
        occupancy = 0.0
        adr = 0.0
        pre_revenue = 0.0
        pre_occupancy = 0.0
        pre_adr = 0.0
        current_date = date(year, month, 1)

        # Compute previous month
        if month == 1:
            previous_date = date(year - 1, 12, 1)
        else:
            previous_date = date(year, month - 1, 1)


        previous_month = previous_date.strftime("%Y-%m")
        current_month = current_date.strftime("%Y-%m")
        SCOPE = 'custom_list'
        TIME_PERIOD = 'year'
        TARGET_UID = "" 
        TARGET_PROPERTY_LIST = [property_uid]

        TARGET_YEAR = year
        TARGET_MONTH = 5 # Used only if TIME_PERIOD = 'month'

        # 5. Set Calculation Models
        #    - Used if TIME_PERIOD = 'month'. Options: ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based', 'all']
        CALCULATION_MODELS = ['checkin_based']
        #    - Used if TIME_PERIOD = 'year'. Options: 'checkin_based', 'checkout_based', etc. (a single model)
        ATTRIBUTION_MODEL_FOR_ANNUAL = 'checkin_based'

        # previous_month_report = generate_full_performance_report(property_uid, previous_month_year, previous_month)
        # print("previous_month_report",previous_month_report)
        # adding  occupancy, adr, total revenue of passing month
        # report = generate_full_performance_report(property_uid, year, month)
        report = run_performance_analysis(
                
                year=TARGET_YEAR,
                scope=SCOPE,
                time_period=TIME_PERIOD,
                target_uid=TARGET_UID,
                target_month=TARGET_MONTH,
                target_property_list=TARGET_PROPERTY_LIST,
                calculation_models=CALCULATION_MODELS,
                annual_attribution_model=ATTRIBUTION_MODEL_FOR_ANNUAL
            )
        # print(report)
        data = {
            "total_properties": 0,
            "total_bookings": 0,
            "my_bookings": 0,
            "others_bookings": 0,
            "total_revenue": {"amount": 0.0, "percent": 0.0},
            "average_daily_rate": {"amount": 0.0, "percent": 0.0},
            "occupancy_rate": {"amount": 0.0, "percent": 0.0},
            "partment_fees": 0.0,
            "_extra": {}
        }
        try:
            target_month = current_month
            print(target_month)
            target_property_uid = report["target_property_list"][0]
            month_data = report['by_property_breakdown'][target_property_uid]['monthly_breakdowns'].get(target_month)

            revenue = occupancy = adr = pre_revenue = pre_occupancy = pre_adr = 0

            if month_data:
                checkin_based = month_data.get("checkin_based_attribution")
                if checkin_based:
                    financials = checkin_based.get("financial_summary", {})
                    print(financials)
                    metrics = checkin_based.get("operational_metrics", {})

                    revenue = float(financials.get("c_pm_gross_income", Decimal('0')))
                    adr = float(metrics.get("adr", Decimal('0')))
                    occupancy = float(metrics.get("occupancy_rate", Decimal('0')))

            # Previous month
            prev_month = previous_month
            prev_month_data = report['by_property_breakdown'][target_property_uid]['monthly_breakdowns'].get(prev_month)

            if prev_month_data:
                checkin_based = prev_month_data.get("checkin_based_attribution")
                if checkin_based:
                    financials = checkin_based.get("financial_summary", {})
                    metrics = checkin_based.get("operational_metrics", {})

                    pre_revenue = float(financials.get("c_pm_gross_income", Decimal('0')))
                    pre_adr = float(metrics.get("adr", Decimal('0')))
                    pre_occupancy = float(metrics.get("occupancy_rate", Decimal('0')))

            # Percentage changes
            monthly_revenue_percent = ((revenue - pre_revenue) / pre_revenue * 100) if pre_revenue else 0
            occupancy_rate_percent = ((occupancy - pre_occupancy) / pre_occupancy * 100) if pre_occupancy else 0
            average_daily_rate_percent = ((adr - pre_adr) / pre_adr * 100) if pre_adr else 0
            data['_extra'] = []

            data['my_bookings'] = 0
            data['others_bookings'] = 0
            data['partment_fees'] = 0

            data['total_revenue']['amount'] = revenue
            data['total_revenue']['percent'] = monthly_revenue_percent

            data['average_daily_rate']['amount'] = adr
            data['average_daily_rate']['percent'] = average_daily_rate_percent

            data['occupancy_rate']['amount'] = occupancy
            data['occupancy_rate']['percent'] = occupancy_rate_percent

            data['total_records'] = 0

        except Exception as e:
            resp_payload['status_code'] = 400
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_upcoming_monthly_payout(cls, month: int, year: int, email: str, property_uid: str = None):
        response_payload = {'status_code': 200, 'data': None, 'error': None}

        data = {
            "upcomming_monthly_payout": {"amount": 0, "date": '', "last_sync": ''},
            "total_monthly_revenue": 0,
            "operating_expenses": 0,
            "_extra": {}
        }
        try:
            

            # start_date = f'{year}-{month}-1'
            # end_date = f'{year}-{month}-{calendar.monthrange(year, month)[1]}'

            # user_properties: pd.DataFrame = HostfullyUtils.get_properties_by_owner(email=email)
            # if property_uid:
            #     user_properties = user_properties[user_properties['uid'] == property_uid]

            # orders = HostfullyUtils.get_orders(property_uid_list=user_properties['uid'].to_list(), with_leads_data=True)
            # orders = orders.merge(user_properties, left_on='lead_propertyUid', right_on='owner__propertyUid', how='left')

            # filtered_orders = orders[
            #     (orders['lead_checkInLocalDateTime'] > start_date) &
            #     (orders['lead_checkInLocalDateTime'] <= end_date) &
            #     (orders['lead_status'].isin(['BOOKED', 'CLOSED'])) &
            #     (orders['lead_type'].isin(['BOOKING']))
            # ]

            # # upcoming_monthly_payout = sum([i['rentNetPrice'] for i in filtered_orders['rent']])
            # # upcoming_monthly_payout = float('%.2f' % upcoming_monthly_payout)
            # temp_1 = {}
            # for _, i in filtered_orders.iterrows():
            #     if i['lead_propertyUid'] not in temp_1:
            #         temp_1[i['lead_propertyUid']] = {'totalAmount': [], 'agencyCommissionRate': i['owner__agencyCommissionRate']}

            #     temp_1[i['lead_propertyUid']]['totalAmount'].append(i['totalAmount'])

            # data['_extra'] = [{
            #     'prop_id': k, 'total_revenue': sum(v['totalAmount']), 'commission': v['agencyCommissionRate']
            # } for k, v in temp_1.items()]

            # monthly_revenue, partment_fees = 0, 0

            # for k, v in temp_1.items():
            #     total_rent = sum(v['totalAmount'])

            #     data['total_monthly_revenue'] += total_rent

            #     if v['agencyCommissionRate']:
            #         commission = (v['agencyCommissionRate'] / 100) * total_rent

            #         # monthly_revenue = revenue - agency_commission
            #         total_rent = total_rent - commission

            #         partment_fees += commission

            #     monthly_revenue += total_rent

            # upcoming_monthly_payout = float('%.2f' % monthly_revenue)
            # partment_fees = float('%.2f' % partment_fees)
            # user_properties: pd.DataFrame = HostfullyUtils.get_properties_by_owner(email=email)
            SCOPE = 'custom_list'
            TIME_PERIOD = 'year'
            TARGET_UID = "" 
            TARGET_PROPERTY_LIST = [property_uid]

            TARGET_YEAR = year
            TARGET_MONTH = 5 # Used only if TIME_PERIOD = 'month'

            # 5. Set Calculation Models
            #    - Used if TIME_PERIOD = 'month'. Options: ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based', 'all']
            CALCULATION_MODELS = ['checkin_based']
            #    - Used if TIME_PERIOD = 'year'. Options: 'checkin_based', 'checkout_based', etc. (a single model)
            ATTRIBUTION_MODEL_FOR_ANNUAL = 'checkin_based'
            report = run_performance_analysis(
                    
                    year=TARGET_YEAR,
                    scope=SCOPE,
                    time_period=TIME_PERIOD,
                    target_uid=TARGET_UID,
                    target_month=TARGET_MONTH,
                    target_property_list=TARGET_PROPERTY_LIST,
                    calculation_models=CALCULATION_MODELS,
                    annual_attribution_model=ATTRIBUTION_MODEL_FOR_ANNUAL
                )
            last_sync_date = datetime.datetime.today().strftime('%d %B %Y')
            next_month_mid_date = f'{year}-{(month + 1)}-14'
            current_date = date(year, month, 1)

            # Compute previous month
            current_month = current_date.strftime("%Y-%m")
            target_month = current_month
            target_month = current_month
            print(target_month)
            target_property_uid = report["target_property_list"][0]
            month_data = report['by_property_breakdown'][target_property_uid]['monthly_breakdowns'].get(target_month)

            revenue = host_payout = partment_fees  = 0.0

            if month_data:
                checkin_based = month_data.get("checkin_based_attribution")
                if checkin_based:
                    financials = checkin_based.get("financial_summary", {})
                    print(financials)
                    metrics = checkin_based.get("operational_metrics", {})

                    revenue = float(financials.get("c_pm_gross_income", Decimal('0')))
                    host_payout = float(financials.get("f_final_host_payout", Decimal('0')))
                    partment_fees = abs(float(financials.get("d_pm_commission_deducted", Decimal('0')))) # <- abs() removes minus
                   
            data['total_monthly_revenue'] = float('%.2f' % revenue)

            data['upcomming_monthly_payout'] = {
                "partment_fees": float('%.2f' % partment_fees),
                "amount":  float('%.2f' % host_payout),
                "date": next_month_mid_date,
                "last_sync": last_sync_date
            }

        except Exception as e:
            response_payload['error'] = str(e)
            response_payload['status_code'] = 400

        response_payload['data'] = data
        return response_payload

    @classmethod
    def get_net_revenue(cls, property_id):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}

        data = {
            "net_revenue": {"amount": 0, "last_sync": datetime.datetime.now().strftime('%d-%B-%Y')},  # dd-month-year
            "total_revenue": 0,
            "operating_expenses": 0,
            "partment_fee": 0
        }
        try:
            pass
        except Exception as e:
            resp_payload['status_code'] = 400
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_property_nights_reserved(cls, property_uid: str, year):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}

        data = {
            "total_bookings": 0,
            "out_of_bookings": 0,
            "January": 0,
            "February": 0,
            "March": 0,
            "April": 0,
            "May": 0,
            "June": 0,
            "July": 0,
            "August": 0,
            "September": 0,
            "October": 0,
            "November": 0,
            "December": 0,
        }

        try:
            start_date, end_date = f'{year}-1-1', f'{year}-12-31'
            today = datetime.datetime.today()
            if year != today.year:
                data['out_of_bookings'] = 366 if calendar.isleap(year) else 365
            else:
                data['out_of_bookings'] = (today - datetime.datetime.strptime(start_date, '%Y-%m-%d')).days

            # all_orders = HostfullyUtils.get_orders_by_property(property_uid=property_uid)
            # all_orders = all_orders.loc[
            #                 (all_orders['lead_checkInLocalDateTime'] >= start_date) &
            #                 (all_orders['lead_checkInLocalDateTime'] <= end_date) &
            #                 (all_orders['lead_status'].isin(['BOOKED', 'CLOSED'])) &
            #                 (all_orders['lead_type'].isin(['BOOKING'])),
            #             :]

            # l1 = [i['rentBreakdowns'] for i in all_orders['rent']]

            # nightly_dates = [j['nightlyDate'] for i in l1 for j in i]
            SCOPE = 'custom_list'
            TIME_PERIOD = 'year'
            TARGET_UID = "" 
            TARGET_PROPERTY_LIST = [property_uid]

            TARGET_YEAR = year
            TARGET_MONTH = 5 # Used only if TIME_PERIOD = 'month'

            # 5. Set Calculation Models
            #    - Used if TIME_PERIOD = 'month'. Options: ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based', 'all']
            CALCULATION_MODELS = ['checkin_based']
            #    - Used if TIME_PERIOD = 'year'. Options: 'checkin_based', 'checkout_based', etc. (a single model)
            ATTRIBUTION_MODEL_FOR_ANNUAL = 'checkin_based'
            report = run_performance_analysis(
                    
                    year=TARGET_YEAR,
                    scope=SCOPE,
                    time_period=TIME_PERIOD,
                    target_uid=TARGET_UID,
                    target_month=TARGET_MONTH,
                    target_property_list=TARGET_PROPERTY_LIST,
                    calculation_models=CALCULATION_MODELS,
                    annual_attribution_model=ATTRIBUTION_MODEL_FOR_ANNUAL
                )
            # last_sync_date = datetime.datetime.today().strftime('%d %B %Y')
            # next_month_mid_date = f'{year}-{(month + 1)}-14'
            # current_date = date(year, month, 1)
            current_month = today.month
            current_year = today.year

            # Calculate next month
            # next_month = current_month + 1
            # next_year = year

            # # Handle December -> January rollover
            # if next_month > 12:
            #     next_month = 1
            #     next_year += 1

            # next_month_mid_date = f"{next_year}-{next_month}-14"
            current_date = date(year, current_month, 1)

            # Compute previous month
            current_month = current_date.strftime("%Y-%m")
            target_month = current_month
            target_month = current_month
            print(target_month)
            target_property_uid = report["target_property_list"][0]
            monthly_breakdowns = report['by_property_breakdown'][target_property_uid]['monthly_breakdowns']

            # Current date info
            today = datetime.datetime.today()
            current_year = today.year
            current_month = today.month

            for month_key, month_data in monthly_breakdowns.items():
                year, month = map(int, month_key.split('-'))

                # Skip months beyond the current month in the current year
                if year > TARGET_YEAR or (year == TARGET_YEAR and TARGET_YEAR == current_year and month > current_month):
                    continue

                month_label = month_name[month]  # 'January', 'February', etc.

                # Get booked nights from operational_metrics
                booked_nights = int(
                    month_data.get("checkin_based_attribution", {})
                            .get("operational_metrics", {})
                            .get("booked_nights_in_month", 0)
                )

                # Store monthly count
                data[month_label] += booked_nights

                # Add to total
                data["total_bookings"] += booked_nights

            # Optionally: Calculate out_of_bookings (days passed in year)
            # start_date = datetime(current_year, 1, 1)
            # data["out_of_bookings"] = (today - start_date).days

        except Exception as e:
            resp_payload['status_code'] = 400
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_bookings_availability(cls, email: str, property_id: str, month: int, year: int):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}
        data = {'price': 0, 'bookings': [], 'my_bookings': [], 'total_bookings': 0}

        try:
            # Month range
            month_start = pd.to_datetime(f'{year}-{month}-01')
            month_end = pd.to_datetime(f'{year}-{month}-{calendar.monthrange(year, month)[1]}')

            # Get all orders
            all_orders = HostfullyUtils.get_orders_by_property(property_uid=property_id)

            # Filter to only booked or closed bookings
            all_orders = all_orders[
                (all_orders['lead_status'].isin(['BOOKED', 'CLOSED'])) &
                (all_orders['lead_type'].isin(['BOOKING']))
            ]

            # Flatten guest information
            all_orders = pd.concat([all_orders, all_orders['lead_guestInformation'].apply(pd.Series)], axis=1)
            all_orders.drop(columns=['lead_guestInformation'], inplace=True)
            all_orders['email'] = all_orders['email'].str.lower()

            # Parse check-in/out as datetime if not already
            all_orders['lead_checkInLocalDateTime'] = pd.to_datetime(all_orders['lead_checkInLocalDateTime'])
            all_orders['lead_checkOutLocalDateTime'] = pd.to_datetime(all_orders['lead_checkOutLocalDateTime'])

            # Filter bookings that overlap with the month
            booking_start = all_orders['lead_checkInLocalDateTime']
            booking_end = all_orders['lead_checkOutLocalDateTime']
            mask = (booking_start <= month_end) & (booking_end >= month_start)
            all_orders = all_orders[mask]

            # Split into my bookings and others
            my_orders = all_orders[all_orders['email'] == email]
            other_orders = all_orders[all_orders['email'] != email]

            # Get price (from first order)
            try:
                data['price'] = all_orders['rent'].head(1).to_list()[0]['rentNetPrice']
            except Exception:
                pass

            # Format my bookings
            my_checkin_checkout_dates = my_orders[['lead_checkInLocalDateTime', 'lead_checkOutLocalDateTime']].transpose().to_dict().values()
            df_my_checkin_checkout_dates = pd.DataFrame(my_checkin_checkout_dates)
            if not df_my_checkin_checkout_dates.empty:
                df_my_checkin_checkout_dates['lead_checkInLocalDateTime'] = df_my_checkin_checkout_dates.lead_checkInLocalDateTime.dt.strftime('%Y-%m-%d')
                df_my_checkin_checkout_dates['lead_checkOutLocalDateTime'] = df_my_checkin_checkout_dates.lead_checkOutLocalDateTime.dt.strftime('%Y-%m-%d')
                df_my_checkin_checkout_dates.rename(columns={'lead_checkInLocalDateTime': 'from', 'lead_checkOutLocalDateTime': 'to'}, inplace=True)
                data['my_bookings'] = list(df_my_checkin_checkout_dates[['from', 'to']].transpose().to_dict().values())

            # Format other bookings
            other_checkin_checkout_dates = other_orders[['lead_checkInLocalDateTime', 'lead_checkOutLocalDateTime']].transpose().to_dict().values()
            df_other_checkin_checkout_dates = pd.DataFrame(other_checkin_checkout_dates)
            if not df_other_checkin_checkout_dates.empty:
                df_other_checkin_checkout_dates['lead_checkInLocalDateTime'] = df_other_checkin_checkout_dates.lead_checkInLocalDateTime.dt.strftime('%Y-%m-%d')
                df_other_checkin_checkout_dates['lead_checkOutLocalDateTime'] = df_other_checkin_checkout_dates.lead_checkOutLocalDateTime.dt.strftime('%Y-%m-%d')
                df_other_checkin_checkout_dates.rename(columns={'lead_checkInLocalDateTime': 'from', 'lead_checkOutLocalDateTime': 'to'}, inplace=True)
                data['bookings'] = list(df_other_checkin_checkout_dates[['from', 'to']].transpose().to_dict().values())

            # Total bookings count
            data['total_bookings'] = len(data['my_bookings']) + len(data['bookings'])

        except Exception as e:
            resp_payload['status_code'] = 400
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_property_reviews(cls, property_id: str):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}
        data = {
            "overall_reviews": 0.0, "reviews": []
        }
        try:
            all_reviews = HostfullyUtils.get_reviews_by_property(property_uid=property_id)
            if not all_reviews.empty:
                data['overall_reviews'] = all_reviews['rating'].mean()
                all_reviews = all_reviews[['uid', 'author', 'date']]
                all_reviews['date'] = all_reviews.date.dt.strftime('%Y-%m-%d')
                all_reviews.rename(columns={'uid': 'guest_id', 'author': 'guest_name', 'date': 'created'}, inplace=True)
                data['reviews'] = list(all_reviews.transpose().to_dict().values())
        except Exception as e:
            resp_payload['status_code'] = 400
            resp_payload['error'] = str(e)

        resp_payload['data'] = data
        return resp_payload

    @classmethod
    def get_landlord_bookings(cls, user_id, detailed_resp):
        resp_payload = {'status_code': 400, 'data': None, 'error': None}
        # try:
        #     msg, data = HostifyUtils.get_reservations_by_user(user_id=user_id, detailed_resp=detailed_resp)
        #
        #     resp_payload['data'] = data
        #
        #     if msg == 'success':
        #         resp_payload['status_code'] = 200
        #     else:
        #         resp_payload['error'] = msg
        #
        # except Exception as e:
        #     resp_payload['error'] = str(e)

        return resp_payload

    @classmethod
    def create_landlord_booking(cls, data):
        resp_payload = {'status_code': 200, 'data': None, 'error': None}
        try:
            status_code, msg, obj = HostfullyUtils.create_landlord_reservation(**data)
            resp_payload['status_code'] = status_code
            if status_code == 201:
                resp_payload['data'] = obj
            else:
                resp_payload['error'] = msg
        except Exception as e:
            resp_payload['status_code'] = 400
            resp_payload['error'] = str(e)

        return resp_payload


class OtherHelper:

    @classmethod
    def get_user_properties(cls, email):
        data = {'new_listings_count': 0, 'new_listings': []}
        user_properties = HostfullyUtils.get_properties_by_owner(email=email)
        user_properties = user_properties[['uid', 'name', 'address']]

        for i in user_properties.iterrows():
            temp = {'id': i[1]['uid'], 'name': i[1]['name'], 'address': '', 'unit': 1}
            addr = i[1]['address']
            temp['address'] = f"{addr['address']}, {addr['state']}, {addr['city']} - {addr['zipCode']}"
            data['new_listings'].append(temp)

        data['new_listings_count'] = len(data['new_listings'])
        return data

    @classmethod
    def get_properties_with_avg_reviews(cls, email=None):
        data = {'new_listings_count': 0, 'new_listings': []}
        properties = HostfullyUtils.get_properties_with_avg_reviews(email=email)
        data['new_listings'] = list(properties.transpose().to_dict().values())
        data['new_listings_count'] = len(data['new_listings'])
        return data

    @classmethod
    def get_property_transactions(cls, property_uid):
        data, error_msg = [], None
        try:
            main_dataframe, error_msg = HostfullyUtils.get_property_orders_transactions_ratings_data(property_uid)

            if not main_dataframe.empty:
                main_dataframe = main_dataframe[['transactionId', 'createdZonedDateTime', 'amount', 'status', 'manual']]
                main_dataframe.loc[main_dataframe['transactionId'] == 0, 'transactionId'] = np.NaN
                main_dataframe.dropna(inplace=True)
                main_dataframe['createdZonedDateTime'] = pd.to_datetime(main_dataframe['createdZonedDateTime'])
                main_dataframe['month'] = pd.DatetimeIndex(main_dataframe['createdZonedDateTime']).strftime('%B %Y')
                main_dataframe['method'] = 'N/A'
                main_dataframe.loc[main_dataframe['manual'] == True, 'method'] = 'Manual'
                main_dataframe.loc[main_dataframe['manual'] == False, 'method'] = 'Online'
                main_dataframe.loc[main_dataframe['manual'] == 0, 'method'] = 'N/A'
                data = main_dataframe.transpose().to_dict().values()
        except Exception as e:
            print('Exception at: get_property_transactions(): ', e)
            error_msg = str(e)

        return data, error_msg

    @classmethod
    def get_bookings(cls, property_uid: str):
        data = []
        df_property = HostfullyUtils.get_property_by_uid(property_uid=property_uid)
        df_property['unit'] = 1

        df_orders = HostfullyUtils.get_orders_by_property(property_uid=property_uid)
        df_orders1 = HostfullyUtils.get_orders_by_property(property_uid=property_uid)
        # df_orders = df_orders[
        #   # (df_orders['lead_status'].isin(['BOOKED', 'CLOSED'])) & (df_orders['lead_type'].isin(['BOOKING']))
        # ]
        # df_orders.rename(columns={'uid': 'orderUid'}, inplace=True)

        # df_reviews = HostfullyUtils.get_reviews_by_lead(df_orders['leadUid'].to_list())
        # if not df_reviews.empty:
        #     df_orders = df_orders.merge(df_reviews[['rating', 'leadUid']], left_on='leadUid', right_on='leadUid',
        #                                 how='left')
        # else:
        #     df_orders['rating'] = 0.0

        # df_property_bookings = df_property.merge(df_orders, left_on='uid', right_on='lead_propertyUid', how='left')
        # df_property_bookings.fillna(0.0, inplace=True)

        # for record in df_property_bookings.itertuples():
        #     nights = len(record.rent['rentBreakdowns'])
        #     rate = record.rent['rentNetPrice']

        #     try:
        #         rate = float('%.2f' % (rate / nights))
        #     except:
        #         rate = 0.0

        #     try:
        #         checkout_str = record.lead_checkOutLocalDateTime
        #         if isinstance(checkout_str, str):
        #             checkout_date = datetime.datetime.strptime(checkout_str, "%Y-%m-%d %H:%M:%S")
        #         else:
        #             checkout_date = checkout_str
        #     except Exception:
        #         checkout_date = datetime.datetime.now()

        #     now = datetime.datetime.now()

        #     if record.lead_status in ["NEW", "PENDING"]:
        #         status = "Confirmed" if checkout_date.date() > now.date() else "Completed"
        #     elif record.lead_status == "BOOKED":
        #         status = "Confirmed" if checkout_date.date() > now.date() else "Completed"
        #     elif record.lead_status in ["CLOSED", "CANCELLED", "DECLINED"]:
        #         status = "Cancelled"
        #     else:
        #         status = record.lead_status

        #     if record.lead_status in ["CLOSED", "CANCELLED", "DECLINED", "BOOKED"]:
        #         temp = {
        #             'id': record.orderUid,
        #             'leadUid': record.leadUid,
        #             'name': f"{record.lead_guestInformation['firstName']} {record.lead_guestInformation['lastName']}",
        #             'stay': f'{record.lead_checkInLocalDateTime} - {record.lead_checkOutLocalDateTime}',
        #             'nights': nights,
        #             'unit': record.unit,
        #             'rate': rate,
        #             'address': f'{record.city}',
        #             # 'status': record.lead_status,
        #             'status': status,
        #             'type': record.lead_type,
        #             'rating': record.rating,
        #             'platform': record.lead_source
        #         }
        #         data.append(temp)

        return df_orders1.to_dict(orient='records')


    @classmethod
    def get_hold_bookings(cls, property_uid, start_date, end_date):
        try:
            if not start_date or not end_date:
                return "'start_date' and 'end_date' are required"

            start_date = pd.to_datetime(start_date, errors='coerce')
            end_date = pd.to_datetime(end_date, errors='coerce')

            if pd.isnull(start_date) or pd.isnull(end_date):
                return "Invalid date format"

            start_date = start_date.date()
            end_date = end_date.date()

            df_property = HostfullyUtils.get_property_by_uid(property_uid=property_uid)

            df_orders = HostfullyUtils.get_orders_by_property(property_uid=property_uid)

            if df_orders.empty:
                return False

            df_property_bookings = df_property.merge(df_orders, left_on='uid', right_on='lead_propertyUid', how='left')

            # Check required columns
            if 'lead_checkInLocalDateTime' not in df_property_bookings.columns or \
                    'lead_checkOutLocalDateTime' not in df_property_bookings.columns or \
                    'lead_type' not in df_property_bookings.columns:
                return df_property_bookings.columns.tolist()

            # Convert date fields
            df_property_bookings['lead_checkInLocalDateTime'] = pd.to_datetime(
                df_property_bookings['lead_checkInLocalDateTime'], errors='coerce'
            )
            df_property_bookings['lead_checkOutLocalDateTime'] = pd.to_datetime(
                df_property_bookings['lead_checkOutLocalDateTime'], errors='coerce'
            )

            # df_filtered = df_property_bookings[
            #     (df_property_bookings['lead_status'] == 'ON_HOLD') &
            #     (
            #             (
            #                     (df_property_bookings['lead_checkInLocalDateTime'].dt.date <= end_date) &
            #                     (df_property_bookings['lead_checkOutLocalDateTime'].dt.date >= start_date)
            #             ) |
            #             (
            #                     (df_property_bookings['lead_checkInLocalDateTime'].dt.date >= start_date) &
            #                     (df_property_bookings['lead_checkOutLocalDateTime'].dt.date <= end_date)
            #             ) |
            #             (
            #                     (df_property_bookings['lead_checkInLocalDateTime'].dt.date <= start_date) &
            #                     (df_property_bookings['lead_checkOutLocalDateTime'].dt.date >= end_date)
            #             )
            #     )
            #
            #     ]

            # if df_filtered.empty:
            #     return "False222222222"
            # else:
            #     return True

            df_filtered = df_property_bookings[
                (df_property_bookings['lead_status'] == 'ON_HOLD') &
                (
                        (df_property_bookings['lead_checkInLocalDateTime'].dt.date < end_date) &
                        (df_property_bookings['lead_checkOutLocalDateTime'].dt.date > start_date)
                )
                ]

            return not df_filtered.empty

        except Exception as e:
            print(f"Error in get_property_status_for_today: {e}")
            return f"{e}"


class AdminLandlordHelper:

    @classmethod
    def get_all_owners(cls):
        try:
            owners_df = HostfullyUtils.get_owners()
            listings = []

            for _, row in owners_df.iterrows():
                listings.append(cls.clean_owner(row))

            return {
                'owners_listings': listings,
            }

        except Exception as e:
            return {
                'status_code': 400,
                'data': None,
                'error': str(e)
            }


    @classmethod
    def get_owners(cls, page=1, page_size=10):
        try:
            owners_df = HostfullyUtils.get_owners()
            total_owners = len(owners_df)

            # Pagination
            start = (page - 1) * page_size
            end = start + page_size

            listings = []
            for _, row in owners_df.iloc[start:end].iterrows():
                listings.append(cls.clean_owner_row(row))

            return {
                'owners_count': total_owners,
                'owners_listings': listings,
                'page': page,
                'page_size': page_size,
                'total_pages': (total_owners + page_size - 1) // page_size,
            }

        except Exception as e:
            return {
                'status_code': 400,
                'data': None,
                'error': str(e)
            }


    @staticmethod
    def clean_owner_row(row):
        email = row.get("email") or row[1]
        register_status = User.objects.filter(email=email).exists()
        return {
            "owner_uid": row.get("uid") or row[0],
            "email": row.get("email") or row[1],
            "first_name": row.get("firstName") or row[2],
            "last_name": row.get("lastName") or row[3],
            "phone": row.get("phone") or row[6],
            "country": row.get("country") or row[10],
            "register_status": register_status,

        }


    @staticmethod
    def clean_owner(row):
        email = row.get("email") or row[1]
        register_status = User.objects.filter(email=email).exists()
        return {
            "email": row.get("email") or row[1],
            "first_name": row.get("firstName") or row[2],
            "last_name": row.get("lastName") or row[3],
            "register_status": register_status,
        }