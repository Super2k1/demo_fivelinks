"""
Django management command to seed all initial data for the system.
This command handles:
1. CoStar agent prompts
2. Test insurance policies (passed and failed examples)
3. Fraud detection rules

Usage:
    python manage.py seed_all_data
"""

from django.core.management.base import BaseCommand
from datetime import datetime, timedelta
from django.utils import timezone


class Command(BaseCommand):
    help = 'Seed all initial data including agent prompts and test insurance policies'
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('\n🚀 Starting database seeding...\n'))
        
        try:
            # Step 1: Seed CoStar prompts
            self.seed_costar_prompts()
            
            # Step 2: Seed test insurance policies
            self.seed_test_insurance_policies()
            
            self.stdout.write(
                self.style.SUCCESS('\n✅ Successfully seeded all data!\n')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'\n❌ Error during seeding: {str(e)}\n')
            )
            raise
    
    def seed_costar_prompts(self):
        """Seed CoStar method prompts for all agents"""
        from ai.costar_prompts import ALL_PROMPTS
        from ai.models import AgentPrompt
        
        self.stdout.write('📝 Seeding CoStar agent prompts...')
        
        created_count = 0
        updated_count = 0
        
        for agent_type, prompt_dict in ALL_PROMPTS.items():
            obj, created = AgentPrompt.objects.update_or_create(
                agent_type=agent_type,
                defaults={
                    'context': prompt_dict['context'],
                    'objective': prompt_dict['objective'],
                    'style': prompt_dict['style'],
                    'tone': prompt_dict['tone'],
                    'audience': prompt_dict['audience'],
                    'response_format': prompt_dict['response'],
                    'version': '2.0',
                }
            )
            if created:
                created_count += 1
            else:
                updated_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'  ✓ {created_count} prompts created, {updated_count} updated')
        )
    
    def seed_test_insurance_policies(self):
        """Seed test insurance policies for fraud detection testing"""
        from documents.models import InsurancePolicy
        
        self.stdout.write('🏢 Seeding test insurance policies...')
        
        # Test Policy 1: PASSED EXAMPLE (Valid policy)
        passed_policy_rules = {
            "policy_number_format": "POL-\\d{4}-\\d{6}",
            "required_fields": [
                "policy_number",
                "issue_date",
                "expiry_date",
                "policyholder_name",
                "vehicle_vin",
                "coverage_types",
                "premium_amount"
            ],
            "coverage_requirements": {
                "min_liability": 1000000,
                "coverage_types": ["liability", "collision", "comprehensive"]
            },
            "fraud_rules": {
                "max_premium_variance": 0.3,
                "min_expiry_days": 30,
                "policy_age_warning": 365
            },
            "expected_fraud_indicators": 0,
            "valid": True,
            "description": "Valid ATLAS ASSURANCE MAROC policy with all required information"
        }
        
        # Test Policy 2: FAILED EXAMPLE (Expired policy)
        failed_policy_rules = {
            "policy_number_format": "POL-\\d{4}-\\d{6}",
            "required_fields": [
                "policy_number",
                "issue_date",
                "expiry_date",
                "policyholder_name",
                "vehicle_vin"
            ],
            "coverage_requirements": {
                "min_liability": 1000000,
            },
            "fraud_rules": {
                "allow_expired": False,
                "expiry_warning_days": 0
            },
            "expected_fraud_indicators": 1,  # Expiration fraud indicator
            "valid": False,
            "status": "EXPIRED",
            "description": "Expired ATLAS ASSURANCE MAROC policy - Should trigger fraud detection"
        }
        
        policies = [
            {
                'name': 'ATLAS_PASSED_EXAMPLE',
                'rules': passed_policy_rules
            },
            {
                'name': 'ATLAS_FAILED_EXAMPLE',
                'rules': failed_policy_rules
            }
        ]
        
        created_count = 0
        updated_count = 0
        
        for policy_data in policies:
            obj, created = InsurancePolicy.objects.update_or_create(
                name=policy_data['name'],
                defaults={'rules': policy_data['rules']}
            )
            if created:
                created_count += 1
            else:
                updated_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'  ✓ {created_count} policies created, {updated_count} updated')
        )
