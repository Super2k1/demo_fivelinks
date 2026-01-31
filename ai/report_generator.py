"""
Document Processing Report Generator
Creates professional reports for insurance documents
"""

from typing import Dict, Any, List
from datetime import datetime
import json

class ReportGenerator:
    """Generate professional document processing reports"""
    
    @staticmethod
    def generate_insurance_report(workflow_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a comprehensive insurance document report"""
        
        extraction_data = workflow_result['stages']['extraction']['toon'].get('data', {})
        summary = workflow_result['summary']
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'document_id': workflow_result['document_id'],
            'status': summary['final_decision'],
            'confidence': summary['confidence'],
            'document_info': {
                'insurance_company': extraction_data.get('insurance_company', 'Not Found'),
                'client_name': extraction_data.get('client_name', 'Not Found'),
            },
            'policy_information': extraction_data.get('policy_details', {}),
            'insured_information': extraction_data.get('insured_information', {}),
            'vehicle_information': extraction_data.get('vehicle_information'),
            'coverage_types': extraction_data.get('coverage_types', {}),
            'contact_information': {
                'email': extraction_data.get('email', 'Not Found'),
                'phone': extraction_data.get('phone', 'Not Found'),
            },
            'compliance': {
                'status': workflow_result['stages']['validation']['toon'].get('compl', False),
                'score': workflow_result['stages']['validation']['toon'].get('c_score', 0),
                'recommendation': workflow_result['stages']['decision']['toon'].get('rec', 'No recommendation'),
            },
            'processing_metrics': {
                'total_fields_extracted': len(extraction_data),
                'total_tokens_used': summary['total_tokens'],
                'processing_cost': summary['total_cost'],
                'overall_confidence': summary['confidence'],
            }
        }
        
        return report
    
    @staticmethod
    def format_report_summary(report: Dict[str, Any]) -> str:
        """Format report as human-readable summary"""
        
        output = f"""
╔═══════════════════════════════════════════════════════════════════════════╗
║                    INSURANCE DOCUMENT PROCESSING REPORT                   ║
║                          Generated: {report['generated_at'][:19]}                          ║
╚═══════════════════════════════════════════════════════════════════════════╝

DOCUMENT IDENTIFICATION
─────────────────────────────────────────────────────────────────────────────
  Insurance Company: {report['document_info']['insurance_company']}
  Policyholder: {report['document_info']['client_name']}
  Status: {report['status'].upper()}
  Confidence: {report['confidence'] * 100:.1f}%

POLICY DETAILS
─────────────────────────────────────────────────────────────────────────────
"""
        
        for key, value in report['policy_information'].items():
            output += f"  {key.replace('_', ' ').title()}: {value}\n"
        
        output += "\nINSURED INFORMATION\n"
        output += "─────────────────────────────────────────────────────────────────────────────\n"
        for key, value in report['insured_information'].items():
            output += f"  {key.replace('_', ' ').title()}: {value}\n"
        
        if report['vehicle_information']:
            output += "\nVEHICLE INFORMATION\n"
            output += "─────────────────────────────────────────────────────────────────────────────\n"
            for key, value in report['vehicle_information'].items():
                output += f"  {key.replace('_', ' ').title()}: {value}\n"
        
        output += "\nCOVERAGE TYPES\n"
        output += "─────────────────────────────────────────────────────────────────────────────\n"
        for coverage in report['coverage_types']:
            output += f"  ✓ {coverage.replace('_', ' ').upper()}\n"
        
        output += "\nCOMPLIANCE ASSESSMENT\n"
        output += "─────────────────────────────────────────────────────────────────────────────\n"
        compliance_status = "✓ COMPLIANT" if report['compliance']['status'] else "✗ NON-COMPLIANT"
        output += f"  Status: {compliance_status}\n"
        output += f"  Compliance Score: {report['compliance']['score'] * 100:.1f}%\n"
        output += f"  Recommendation: {report['compliance']['recommendation']}\n"
        
        output += "\nPROCESSING METRICS\n"
        output += "─────────────────────────────────────────────────────────────────────────────\n"
        output += f"  Fields Extracted: {report['processing_metrics']['total_fields_extracted']}\n"
        output += f"  Tokens Used: {report['processing_metrics']['total_tokens_used']}\n"
        output += f"  Processing Cost: ${report['processing_metrics']['processing_cost']:.6f}\n"
        output += f"  Overall Confidence: {report['processing_metrics']['overall_confidence'] * 100:.1f}%\n"
        
        output += "\n" + "═" * 79 + "\n"
        
        return output
