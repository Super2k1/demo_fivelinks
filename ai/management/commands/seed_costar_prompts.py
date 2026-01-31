"""
Django management command to seed CoStar prompts into the database.

Usage:
    python manage.py seed_costar_prompts
"""

from django.core.management.base import BaseCommand, CommandError
from ai.costar_prompts import seed_agent_prompts


class Command(BaseCommand):
    help = 'Seed the database with CoStar method prompts for all agents'
    
    def handle(self, *args, **options):
        try:
            result = seed_agent_prompts()
            self.stdout.write(
                self.style.SUCCESS(f'✓ Successfully seeded agent prompts\n{result}')
            )
        except Exception as e:
            raise CommandError(f'Failed to seed prompts: {str(e)}')
