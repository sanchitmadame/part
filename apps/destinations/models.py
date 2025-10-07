import io
import mimetypes

from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.master.image_compress import compress_image
from apps.master.models import BaseContent, City
from apps.properties.models import Property


class ThingsToDoTag(BaseContent):
    title = models.CharField(_('title'), max_length=60, unique=True, null=False, blank=False)
    bg_color = models.CharField(_('bg color'), max_length=10, default='#FFFFFF')

    def __str__(self):
        return f'{self.title}'

    class Meta:
        ordering = ["-id"]
        db_table = 'luxurydestination_thingstodotag'


class WeatherType(BaseContent):
    title = models.CharField(_('title'), max_length=60, unique=True, null=False, blank=False)
    icon = models.ImageField(_('icon'), upload_to='weather_type', null=True, blank=True)

    def __str__(self):
        return f'{self.title}'

    class Meta:
        ordering = ["-id"]
        db_table = 'luxurydestination_weathertype'

    def save(self, *args, **kwargs):
        if self.icon:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.icon.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.icon)

                if compressed_image:
                    self.icon = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.icon.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
        super().save(*args, **kwargs)


class TransportationType(BaseContent):
    title = models.CharField(_('title'), max_length=60, unique=True, null=False, blank=False)
    icon = models.ImageField(_('icon'), upload_to='transportation_type', null=True, blank=True)

    def __str__(self):
        return f'{self.title}'

    class Meta:
        ordering = ["-id"]
        db_table = 'luxurydestination_transportationtype'

    def save(self, *args, **kwargs):
        if self.icon:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.icon.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.icon)

                if compressed_image:
                    self.icon = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.icon.name,
                        content_type,
                        len(compressed_image),
                        None
                    )

        super().save(*args, **kwargs)


class LuxuryDestination(BaseContent):
    city = models.OneToOneField(City, on_delete=models.CASCADE)
    weather_type = models.ForeignKey(WeatherType, on_delete=models.CASCADE)
    temperature = models.CharField(_('temperature'), max_length=25)
    visit_slow = models.CharField(_('visit slow'), max_length=35)
    visit_peak = models.CharField(_('visit slow'), max_length=35)
    card_image = models.ImageField(_('card image'), upload_to='luxury_dest_card')
    main_image = models.ImageField(_('main image'), upload_to='luxury_dest_main')
    latitude = models.FloatField(_('latitude'), default=0.0)
    longitude = models.FloatField(_('longitude'), default=0.0)
    description = models.TextField(_('description'), null=True, blank=True, default='')
    is_top_destination = models.BooleanField(_('is top destination'), default=False)
    slug = models.SlugField(unique=True, null=True, default=None)

    def __str__(self):
        return f'{self.city}'

    class Meta:
        ordering = ["-id"]
        db_table = 'luxurydestination_luxurydestination'

    def save(self, *args, **kwargs):
        if self.card_image:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.card_image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.card_image)

                if compressed_image:
                    self.card_image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.card_image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )

        if self.main_image:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.main_image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.main_image)

                if compressed_image:
                    self.main_image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.main_image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )

        super().save(*args, **kwargs)


class LuxuryDestinationProperty(BaseContent):
    property = models.ForeignKey(Property, on_delete=models.CASCADE)
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)

    def __str__(self):
        return f'{self.property}: {self.luxury_destination}'

    class Meta:
        ordering = ["-id"]
        unique_together = ('property', 'luxury_destination')
        db_table = 'luxurydestination_luxurydestinationproperty'


class LuxuryDestinationTransport(BaseContent):
    transportation_type = models.ForeignKey(TransportationType, on_delete=models.CASCADE)
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)

    def __str__(self):
        return f'{self.transportation_type}: {self.luxury_destination}'

    class Meta:
        ordering = ["-id"]
        unique_together = ('transportation_type', 'luxury_destination')
        db_table = 'luxurydestination_luxurydestinationtransport'


class AllAboutDestination(BaseContent):
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)
    title = models.CharField(_('title'), max_length=100)
    description = models.TextField(_('description'))

    def __str__(self):
        return f'{self.title}'

    class Meta:
        ordering = ["-id"]
        db_table = 'luxurydestination_allaboutdestination'


class CityGallery(BaseContent):
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)
    image = models.ImageField(_('image'), upload_to='city_gallery')

    class Meta:
        ordering = ["-id"]
        db_table = 'luxurydestination_citygallery'

    def save(self, *args, **kwargs):
        if self.image:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.image)

                if compressed_image:
                    self.image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
        super().save(*args, **kwargs)


class EssentialThingsToDo(BaseContent):
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)
    title = models.CharField(_('title'), max_length=255)
    description = models.TextField(_('description'), blank=True, null=True, default='')
    rating = models.FloatField(_('rating'), default=0.0, null=True)
    price_range = models.CharField(_('price range'), max_length=20, blank=True, null=True, default='')
    image = models.ImageField(_('image'), upload_to='essential_things_to_do', null=True, default=None)

    class Meta:
        ordering = ["-id"]
        unique_together = ('luxury_destination', 'title')
        db_table = 'luxurydestination_essentialthingstodo'

    def save(self, *args, **kwargs):
        if self.image:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.image)

                if compressed_image:
                    self.image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
        super().save(*args, **kwargs)


class EssentialThingsTags(BaseContent):
    things_to_do_tag = models.ForeignKey(ThingsToDoTag, on_delete=models.CASCADE)
    essential_things_to_do = models.ForeignKey(EssentialThingsToDo, on_delete=models.CASCADE)

    class Meta:
        ordering = ["-id"]
        unique_together = ('things_to_do_tag', 'essential_things_to_do')
        db_table = 'luxurydestination_essentialthingstags'


class RealEstateIndex(BaseContent):
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)
    index_title = models.CharField(_('index title'), max_length=60)
    value = models.FloatField(_('value'), default=0.0)

    class Meta:
        ordering = ["-id"]
        unique_together = ('luxury_destination', 'index_title', 'value')
        db_table = 'luxurydestination_realestateindex'


class AverageRentalYield(BaseContent):
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)
    q1_value = models.FloatField(_('q1 value'), default=0.0)
    q2_value = models.FloatField(_('q2 value'), default=0.0)
    q3_value = models.FloatField(_('q3 value'), default=0.0)
    q4_value = models.FloatField(_('q4 value'), default=0.0)
    year = models.IntegerField(_('year'))

    class Meta:
        ordering = ["-id"]
        unique_together = ('luxury_destination', 'year')
        db_table = 'luxurydestination_averagerentalyield'


class PropertyAppreciation(BaseContent):
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)
    percentage = models.FloatField(_('percentage'), default=0.0)
    year = models.IntegerField(_('year'))

    class Meta:
        ordering = ["-id"]
        unique_together = ('luxury_destination', 'year')
        db_table = 'luxurydestination_propertyappreciation'


class PriceToRentRatio(BaseContent):
    luxury_destination = models.ForeignKey(LuxuryDestination, on_delete=models.CASCADE)
    value = models.FloatField(_('value'), default=0.0)
    year = models.IntegerField(_('year'))

    class Meta:
        ordering = ["-id"]
        unique_together = ('luxury_destination', 'year')
        db_table = 'luxurydestination_pricetorentratio'
