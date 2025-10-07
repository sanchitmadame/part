"""
Permission Audit Command.

This command provides audit and validation functionality for the permission system.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import models
from apps.permissions.models import UserRole, Relationship, PermissionLog
import json

User = get_user_model()


class Command(BaseCommand):
    help = 'Audit and validate permission system data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            choices=['admin', 'relationships', 'logs', 'all'],
            default='all',
            help='Type of audit to run'
        )
        parser.add_argument(
            '--user-id',
            help='Audit specific user by ID'
        )
        parser.add_argument(
            '--export',
            help='Export audit results to file'
        )

    def handle(self, *args, **options):
        audit_type = options['type']
        user_id = options.get('user_id')
        export_file = options.get('export')

        results = {}

        if audit_type in ['admin', 'all']:
            results['admin'] = self._audit_admin_permissions(user_id)
        
        if audit_type in ['relationships', 'all']:
            results['relationships'] = self._audit_relationships(user_id)
        
        if audit_type in ['logs', 'all']:
            results['logs'] = self._audit_permission_logs(user_id)

        self._display_results(results)

        if export_file:
            self._export_results(results, export_file)

    def _audit_admin_permissions(self, user_id=None):
        """Audit admin permission assignments."""
        self.stdout.write(self.style.SUCCESS('🔍 Auditing Admin Permissions...'))
        
        query = UserRole.objects.all()
        if user_id:
            query = query.filter(user_id=user_id)

        results = {
            'total_roles': query.count(),
            'active_roles': query.filter(is_active=True).count(),
            'inactive_roles': query.filter(is_active=False).count(),
            'roles_by_type': {},
            'users_with_multiple_roles': [],
        }

        # Count roles by type
        for role in query.values('role_name').distinct():
            role_name = role['role_name']
            count = query.filter(role_name=role_name, is_active=True).count()
            results['roles_by_type'][role_name] = count

        # Find users with multiple roles
        from django.db.models import Count
        multi_role_users = (
            query.filter(is_active=True)
            .values('user__primary_email')
            .annotate(role_count=Count('role_name'))
            .filter(role_count__gt=1)
        )
        
        for user in multi_role_users:
            user_roles = query.filter(
                user__primary_email=user['user__primary_email'],
                is_active=True
            ).values_list('role_name', flat=True)
            
            results['users_with_multiple_roles'].append({
                'email': user['user__primary_email'],
                'roles': list(user_roles)
            })

        return results

    def _audit_relationships(self, user_id=None):
        """Audit user relationships."""
        self.stdout.write(self.style.SUCCESS('🔍 Auditing User Relationships...'))
        
        query = Relationship.objects.all()
        if user_id:
            query = query.filter(
                models.Q(initiator_id=user_id) | models.Q(target_id=user_id)
            )

        results = {
            'total_relationships': query.count(),
            'by_type': {},
            'by_status': {},
            'pending_invitations': query.filter(status='INVITED').count(),
            'orphaned_relationships': 0,
        }

        # Count by type
        for rel_type in ['FAMILY', 'FRIEND', 'STAFF_TO_CUSTOMER', 'CUSTOMER_TO_CUSTOMER']:
            count = query.filter(relationship_type=rel_type).count()
            results['by_type'][rel_type] = count

        # Count by status
        for status in ['INVITED', 'ACCEPTED', 'DECLINED', 'REVOKED']:
            count = query.filter(status=status).count()
            results['by_status'][status] = count

        # Check for orphaned relationships (users that don't exist)
        from django.db.models import Q
        orphaned = query.filter(
            Q(initiator__isnull=True) | Q(target__isnull=True)
        ).count()
        results['orphaned_relationships'] = orphaned

        return results

    def _audit_permission_logs(self, user_id=None):
        """Audit permission change logs."""
        self.stdout.write(self.style.SUCCESS('🔍 Auditing Permission Logs...'))
        
        try:
            query = PermissionLog.objects.all()
            if user_id:
                query = query.filter(
                    models.Q(performed_by_id=user_id) | models.Q(affected_user_id=user_id)
                )

            results = {
                'total_logs': query.count(),
                'by_action': {},
                'by_resource_type': {},
                'recent_changes': [],
            }

            # Count by action
            for action in ['CREATE', 'UPDATE', 'DELETE', 'GRANT', 'REVOKE', 'SUSPEND', 'ACTIVATE']:
                count = query.filter(action=action).count()
                if count > 0:
                    results['by_action'][action] = count

            # Count by resource type
            for resource_type in ['USER_ROLE', 'RELATIONSHIP', 'ADMIN_USER', 'PERMISSION']:
                count = query.filter(resource_type=resource_type).count()
                if count > 0:
                    results['by_resource_type'][resource_type] = count

            # Get recent changes (last 10)
            recent = query.order_by('-created_at')[:10]
            for log in recent:
                results['recent_changes'].append({
                    'action': log.action,
                    'resource_type': log.resource_type,
                    'performed_by': log.performed_by.primary_email if log.performed_by else 'System',
                    'affected_user': log.affected_user.primary_email if log.affected_user else 'N/A',
                    'created_at': log.created_at.isoformat(),
                    'description': log.description,
                })

        except Exception as e:
            results = {'error': f'PermissionLog model not available: {str(e)}'}

        return results

    def _display_results(self, results):
        """Display audit results."""
        for audit_type, data in results.items():
            self.stdout.write(f'\n📊 {audit_type.upper()} AUDIT RESULTS:')
            self.stdout.write('-' * 50)
            
            if isinstance(data, dict) and 'error' in data:
                self.stdout.write(self.style.WARNING(f"⚠️  {data['error']}"))
                continue

            self._print_dict(data, indent=0)

    def _print_dict(self, data, indent=0):
        """Recursively print dictionary data."""
        prefix = '  ' * indent
        
        for key, value in data.items():
            if isinstance(value, dict):
                self.stdout.write(f'{prefix}{key}:')
                self._print_dict(value, indent + 1)
            elif isinstance(value, list):
                self.stdout.write(f'{prefix}{key}: ({len(value)} items)')
                for item in value[:5]:  # Show first 5 items
                    if isinstance(item, dict):
                        self.stdout.write(f'{prefix}  - {item}')
                    else:
                        self.stdout.write(f'{prefix}  - {item}')
                if len(value) > 5:
                    self.stdout.write(f'{prefix}  ... and {len(value) - 5} more')
            else:
                self.stdout.write(f'{prefix}{key}: {value}')

    def _export_results(self, results, filename):
        """Export results to JSON file."""
        try:
            with open(filename, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            self.stdout.write(
                self.style.SUCCESS(f'✅ Audit results exported to {filename}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Failed to export results: {str(e)}')
            )
