"""
Standardized booking service following the new service layer patterns.
"""

from datetime import datetime, date
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.common.services.base_service import DomainService
from apps.common.helpers.custom_exception import CustomAPIException
from apps.booking.models import Booking, Season
from apps.properties.models import Property, UserQuota
from apps.accounts.models import User


class BookingService(DomainService):
    """
    Service for managing booking operations with standardized patterns.
    """
    
    def __init__(self, request=None, user=None):
        super().__init__(request, user, model_class=Booking)
    
    def check_booking_eligibility(self, user_id: str, property_id: int) -> dict:
        """
        Check if user is eligible for booking based on quota availability.
        
        Args:
            user_id: UUID of the user
            property_id: ID of the property
            
        Returns:
            Dictionary with eligibility status and details
        """
        try:
            user = self.get_object_or_404(User, user_id=user_id)
            property_obj = self.get_object_or_404(Property, id=property_id)
            
            # Get current pending bookings
            today = datetime.now().date()
            pending_bookings = Booking.objects.filter(
                user=user,
                property_id=property_obj,
                start_date__date__gte=today,
                booking_status=1  # Pending status
            )
            
            eligibility_details = {
                "is_eligible": True,
                "pending_bookings_count": pending_bookings.count(),
                "quota_details": [],
                "restrictions": []
            }
            
            # Check quota availability for each pending booking
            for booking in pending_bookings:
                quota_impact = self._calculate_quota_impact(booking, user, property_obj)
                eligibility_details["quota_details"].append(quota_impact)
            
            self.audit_log(
                event_type="BOOKING_ELIGIBILITY_CHECK",
                details={
                    "user_id": str(user_id),
                    "property_id": property_id,
                    "is_eligible": eligibility_details["is_eligible"]
                }
            )
            
            return self.success_response(
                data=eligibility_details,
                message="Booking eligibility checked successfully"
            )
            
        except Exception as e:
            return self.handle_exception(e, "booking eligibility check")
    
    @transaction.atomic
    def process_quota_deduction(self, user_id: str, property_id: int) -> dict:
        """
        Process quota deduction for pending bookings.
        
        Args:
            user_id: UUID of the user
            property_id: ID of the property
            
        Returns:
            Dictionary with processing results
        """
        try:
            user = self.get_object_or_404(User, user_id=user_id)
            property_obj = self.get_object_or_404(Property, id=property_id)
            
            today = datetime.now().date()
            pending_bookings = Booking.objects.filter(
                user=user,
                property_id=property_obj,
                start_date__date__gte=today,
                booking_status=1
            )
            
            processed_bookings = []
            
            for booking in pending_bookings:
                result = self._process_single_booking_quota(booking, user, property_obj)
                processed_bookings.append(result)
            
            self.audit_log(
                event_type="QUOTA_DEDUCTION_PROCESSED",
                details={
                    "user_id": str(user_id),
                    "property_id": property_id,
                    "processed_count": len(processed_bookings)
                }
            )
            
            return self.success_response(
                data={"processed_bookings": processed_bookings},
                message=f"Processed quota deduction for {len(processed_bookings)} bookings"
            )
            
        except Exception as e:
            return self.handle_exception(e, "quota deduction processing")
    
    def _calculate_quota_impact(self, booking, user, property_obj) -> dict:
        """
        Calculate the quota impact for a specific booking.
        
        Args:
            booking: Booking instance
            user: User instance
            property_obj: Property instance
            
        Returns:
            Dictionary with quota impact details
        """
        start_season = booking.start_season
        end_season = booking.end_season
        booking_details = booking.booking_details
        start_date_year = booking.start_date.year
        end_date_year = booking.end_date.year
        
        quota_impact = {
            "booking_id": booking.id,
            "start_date": booking.start_date,
            "end_date": booking.end_date,
            "seasons_affected": [],
            "total_nights": booking_details.get("total_day_count", 0),
            "stays_affected": 0
        }
        
        if start_date_year == end_date_year:
            # Same year booking
            quota_impact["seasons_affected"] = self._get_same_year_quota_impact(
                booking, user, property_obj, start_season, end_season, booking_details
            )
        else:
            # Cross-year booking
            quota_impact["seasons_affected"] = self._get_cross_year_quota_impact(
                booking, user, property_obj, booking_details
            )
        
        return quota_impact
    
    def _get_same_year_quota_impact(self, booking, user, property_obj, start_season, end_season, booking_details) -> list:
        """Get quota impact for same-year bookings."""
        year = booking.start_date.year
        affected_seasons = []
        
        try:
            user_quotas = UserQuota.objects.filter(
                user=user,
                property_id=property_obj,
                year=year
            )
            
            if start_season.id == end_season.id:
                # Single season booking
                total_days = booking_details.get("total_day_count", 0)
                quota = user_quotas.filter(season_id=start_season.id).first()
                
                if quota:
                    affected_seasons.append({
                        "season": start_season.name,
                        "nights_to_deduct": total_days,
                        "stays_to_deduct": 1,
                        "available_nights": quota.available_nights,
                        "available_stays": quota.available_stays
                    })
            else:
                # Multi-season booking
                start_days = booking_details.get("start_season_days_count", 0)
                end_days = booking_details.get("end_season_days_count", 0)
                
                start_quota = user_quotas.filter(season_id=start_season.id).first()
                end_quota = user_quotas.filter(season_id=end_season.id).first()
                
                if start_quota:
                    affected_seasons.append({
                        "season": start_season.name,
                        "nights_to_deduct": start_days,
                        "stays_to_deduct": 1 if start_days >= end_days else 0,
                        "available_nights": start_quota.available_nights,
                        "available_stays": start_quota.available_stays
                    })
                
                if end_quota and end_days > 0:
                    affected_seasons.append({
                        "season": end_season.name,
                        "nights_to_deduct": end_days,
                        "stays_to_deduct": 1 if end_days > start_days else 0,
                        "available_nights": end_quota.available_nights,
                        "available_stays": end_quota.available_stays
                    })
        
        except Exception as e:
            self.log_error(f"Error calculating same-year quota impact: {str(e)}", e)
        
        return affected_seasons
    
    def _get_cross_year_quota_impact(self, booking, user, property_obj, booking_details) -> list:
        """Get quota impact for cross-year bookings."""
        start_year = booking.start_date.year
        end_year = booking.end_date.year
        affected_seasons = []
        
        try:
            # Get quotas for both years
            start_year_quotas = UserQuota.objects.filter(
                user=user,
                property_id=property_obj,
                year=start_year
            )
            
            end_year_quotas = UserQuota.objects.filter(
                user=user,
                property_id=property_obj,
                year=end_year
            )
            
            # Process start year impact
            start_year_days = booking_details.get("total_day_count_start_year", 0)
            if start_year_days > 0:
                start_season = booking.start_season
                quota = start_year_quotas.filter(season_id=start_season.id).first()
                
                if quota:
                    affected_seasons.append({
                        "season": f"{start_season.name} ({start_year})",
                        "nights_to_deduct": start_year_days,
                        "stays_to_deduct": 1,
                        "available_nights": quota.available_nights,
                        "available_stays": quota.available_stays
                    })
            
            # Process end year impact
            end_year_days = booking_details.get("total_day_count_end_year", 0)
            if end_year_days > 0:
                end_season = booking.end_season
                quota = end_year_quotas.filter(season_id=end_season.id).first()
                
                if quota:
                    affected_seasons.append({
                        "season": f"{end_season.name} ({end_year})",
                        "nights_to_deduct": end_year_days,
                        "stays_to_deduct": 1,
                        "available_nights": quota.available_nights,
                        "available_stays": quota.available_stays
                    })
        
        except Exception as e:
            self.log_error(f"Error calculating cross-year quota impact: {str(e)}", e)
        
        return affected_seasons
    
    def _process_single_booking_quota(self, booking, user, property_obj) -> dict:
        """
        Process quota deduction for a single booking.
        
        Args:
            booking: Booking instance
            user: User instance
            property_obj: Property instance
            
        Returns:
            Dictionary with processing results
        """
        try:
            start_season = booking.start_season
            end_season = booking.end_season
            booking_details = booking.booking_details
            start_date_year = booking.start_date.year
            end_date_year = booking.end_date.year
            
            result = {
                "booking_id": booking.id,
                "status": "success",
                "quotas_updated": [],
                "error": None
            }
            
            if start_date_year == end_date_year:
                # Same year processing
                self._process_same_year_quota(
                    booking, user, property_obj, start_season, end_season, 
                    booking_details, start_date_year, result
                )
            else:
                # Cross year processing
                self._process_cross_year_quota(
                    booking, user, property_obj, booking_details, 
                    start_date_year, end_date_year, result
                )
            
            return result
            
        except Exception as e:
            self.log_error(f"Error processing booking quota: {str(e)}", e)
            return {
                "booking_id": booking.id,
                "status": "error",
                "quotas_updated": [],
                "error": str(e)
            }
    
    def _process_same_year_quota(self, booking, user, property_obj, start_season, 
                                end_season, booking_details, year, result):
        """Process quota deduction for same-year booking."""
        user_quotas = UserQuota.objects.filter(
            user=user,
            property_id=property_obj,
            year=year
        )
        
        if start_season.id == end_season.id:
            # Single season
            total_days = booking_details.get("total_day_count", 0)
            quota = user_quotas.filter(season_id=start_season.id).first()
            
            if quota:
                quota.available_nights -= total_days
                quota.available_stays -= 1
                quota.save()
                
                result["quotas_updated"].append({
                    "season": start_season.name,
                    "nights_deducted": total_days,
                    "stays_deducted": 1
                })
        else:
            # Multi-season
            start_days = booking_details.get("start_season_days_count", 0)
            end_days = booking_details.get("end_season_days_count", 0)
            
            start_quota = user_quotas.filter(season_id=start_season.id).first()
            end_quota = user_quotas.filter(season_id=end_season.id).first()
            
            if start_quota:
                start_quota.available_nights -= start_days
                if start_days >= end_days:
                    start_quota.available_stays -= 1
                start_quota.save()
                
                result["quotas_updated"].append({
                    "season": start_season.name,
                    "nights_deducted": start_days,
                    "stays_deducted": 1 if start_days >= end_days else 0
                })
            
            if end_quota and end_days > 0:
                end_quota.available_nights -= end_days
                if end_days > start_days:
                    end_quota.available_stays -= 1
                end_quota.save()
                
                result["quotas_updated"].append({
                    "season": end_season.name,
                    "nights_deducted": end_days,
                    "stays_deducted": 1 if end_days > start_days else 0
                })
    
    def _process_cross_year_quota(self, booking, user, property_obj, booking_details, 
                                 start_year, end_year, result):
        """Process quota deduction for cross-year booking."""
        # Process start year
        start_year_days = booking_details.get("total_day_count_start_year", 0)
        if start_year_days > 0:
            start_quota = UserQuota.objects.filter(
                user=user,
                property_id=property_obj,
                year=start_year,
                season_id=booking.start_season.id
            ).first()
            
            if start_quota:
                start_quota.available_nights -= start_year_days
                start_quota.available_stays -= 1
                start_quota.save()
                
                result["quotas_updated"].append({
                    "season": f"{booking.start_season.name} ({start_year})",
                    "nights_deducted": start_year_days,
                    "stays_deducted": 1
                })
        
        # Process end year
        end_year_days = booking_details.get("total_day_count_end_year", 0)
        if end_year_days > 0:
            end_quota = UserQuota.objects.filter(
                user=user,
                property_id=property_obj,
                year=end_year,
                season_id=booking.end_season.id
            ).first()
            
            if end_quota:
                end_quota.available_nights -= end_year_days
                end_quota.available_stays -= 1
                end_quota.save()
                
                result["quotas_updated"].append({
                    "season": f"{booking.end_season.name} ({end_year})",
                    "nights_deducted": end_year_days,
                    "stays_deducted": 1
                })
    
    def get_user_booking_summary(self, user_id: str, property_id: int = None) -> dict:
        """
        Get comprehensive booking summary for a user.
        
        Args:
            user_id: UUID of the user
            property_id: Optional property ID to filter by
            
        Returns:
            Dictionary with booking summary
        """
        try:
            user = self.get_object_or_404(User, user_id=user_id)
            
            filters = {"user": user}
            if property_id:
                filters["property_id"] = property_id
            
            bookings = Booking.objects.filter(**filters)
            
            summary = {
                "total_bookings": bookings.count(),
                "active_bookings": bookings.filter(booking_status=1).count(),
                "completed_bookings": bookings.filter(booking_status=2).count(),
                "cancelled_bookings": bookings.filter(booking_status=0).count(),
                "upcoming_bookings": bookings.filter(
                    start_date__date__gte=datetime.now().date()
                ).count()
            }
            
            return self.success_response(
                data=summary,
                message="Booking summary retrieved successfully"
            )
            
        except Exception as e:
            return self.handle_exception(e, "booking summary retrieval")
