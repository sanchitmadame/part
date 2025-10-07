from dataclasses import dataclass, asdict


@dataclass
class PMSPropertyPhoto:
    photo_uid: str = ""
    property_uid: str = ""
    display_order: int = None
    original_img_url: str = ""
    small_img_url: str = ""
    medium_img_url: str = ""
    large_img_url: str = ""

    def __str__(self):
        return str(self.__dict__)

    def __repr__(self):
        return str(self)

    def to_dict(self):
        try:
            return asdict(self)
        except Exception as e:
            print(f'Exception at: to_dict(): {e}')
        return None


@dataclass
class PMSProperty:
    agency_uid: str = None

    property_uid: str = ''
    name: str = ''

    country: str = ''
    country_code: str = ''

    state: str = ''
    state_code: str = ''

    city: str = ''
    city_code: str = ''

    zipcode: str = ''

    lat: float = None
    lng: float = None

    base_guests: int = 0
    max_guests: int = 0
    min_stay: int = 0
    max_stay: int = 0
    bedrooms: int = 0
    bathrooms: int = 0
    beds: int = 0

    currency: str = ''

    daily_rate: float = 0.0
    daily_rate_date: str = None

    tax_rate: str = ''

    service_fee: float = 0.0
    service_fee_type: str = ''

    security_deposit: str = ''
    cleaning_fee: str = ''
    extra_guest_fee: str = ''

    is_active: bool = None
    cancellation_policy : str = ''
    main_photo: str = ''
    other_photos: list = list

    reviews_count: int = 0
    overall_reviews: float = 0.0
    grouped_reviews: dict = dict

    check_in_time_start: str = ''
    check_in_time_end :str = ''
    check_in_time_flexible :bool = None
    check_out_time : str = ''

    def to_dict(self):
        try:
            return asdict(self)
        except Exception as e:
            print(f'Exception at: PMSProperty.to_dict(): {e}')
        return None

    @classmethod
    def objects_to_dicts(cls, pms_property_list):
        try:
            return [asdict(i) for i in pms_property_list]
        except Exception as e:
            print(f'Exception at: PMSProperty.objects_to_dicts(): {e}')
        return []


@dataclass
class PMSPropertyRules:
    property_uid: str = ''
    uid: str = ''
    rule: str = ''
    description: str = ''


@dataclass
class PMSPropertyReviews:
    property_uid: str = ''
    lead_uid: str = ''
    uid: str = ''
    author: str = ''
    title: str = ''
    content: str = ''
    rating: str = ''
    date: str = ''
    source: str = ''
    private_feedback: str = ''


@dataclass
class PMSPropertyAmenities:
    property_uid: str = ''
    uid: str = ''
    amenity: str = ''
    category: str = ''
    description: str = ''


@dataclass
class PMSPropertyDetail(PMSProperty):
    short_summary: str = ''
    summary: str = ''
    notes: str = ''
    access: str = ''
    transit: str = ''
    interaction: str = ''
    neighbourhood: str = ''
    space: str = ''
    house_manual: str = ''
    locale: str = ''

    property_rules: list = list
    property_reviews: list = list
    property_amenities: list = list

    def to_dict(self):
        try:
            return asdict(self)
        except Exception as e:
            print(f'Exception at: PMSPropertyDetail.to_dict(): {e}')
        return None

    @classmethod
    def objects_to_dicts(cls, pms_property_details_list):
        try:
            return [asdict(i) for i in pms_property_details_list]
        except Exception as e:
            print(f'Exception at: PMSPropertyDetail.objects_to_dicts(): {e}')
        return []


@dataclass
class BookingHistory:
    custom_status: str = ''
    status: str = ''
    order_uid: str = ''
    lead_uid: str = ''
    source: str = ''

    booking_date: str = ''
    checkin_date: str = ''
    checkout_date: str = ''
    nights_count: str = ''
    number_of_adults: str = ''

    promocode: str = ''

    rent: float = 0
    total_bill_amount: float = 0
    total_taxes_amount: float = 0
    channel_commission: float = 0
    currency: str = ''

    first_name: str = ''
    last_name: str = ''
    email: str = ''
    phone_code: str = ''
    phone_number: str = ''
    country: str = ''

    property_uid: str = ''
    property_name: str = ''
    beds: int = 0
    bedrooms: int = 0
    bathrooms: int = 0
    property_image: str = ''
    lat: float = 0.0
    lng: float = 0.0
    property_city: str = ''
    property_state: str = ''
    property_country: str = ''

    amenities: list = list

    @classmethod
    def objects_to_dicts(cls, booking_history_list):
        try:
            return [asdict(i) for i in booking_history_list]
        except Exception as e:
            print(f'Exception at: BookingHistory.objects_to_dicts(): {e}')
        return []
