import json
#local imports
from pdf_generator import generate_report_pdf
# from pdf_generator2 import generate_enhanced_report_pdf
from utils import *

def main():
    """Main function to process JSON data and create charts"""
    
    # Load JSON data
    json_file_path = "platform_data.json" 
    
    try:
        # Load JSON data
        json_data = load_json_data(json_file_path)

        # Process JSON data into DataFrames
        platform_dataframes = process_platform_json_data(json_data)

        platform_data = prepare_data_with_plots(platform_dataframes,metric='ctr')

        campaign_info = {
            'campaign_name': 'Spring Sale',
            'customer_name':"Aryan",
            'brand_name': 'Amul pvt ltd',
            'objective': 'Traffic',
            'logo_path': r'images/logo.png',
            'platforms': list(platform_data.keys()),
            'start_date': '2024-03-01',
            'end_date': '2024-03-31'
        }

        ## In insights and actions in the prepared data
        platform_data = add_insights_and_actions(platform_data=platform_data,json_data=json_data)
                
        # Generate PDF report (assuming you have the create_multi_platform_report function)

        print("Generating PDF report...")
        generate_report_pdf(
            campaign_info=campaign_info,
            platforms_data=platform_data           
        )

        
        print(f"Successfully processed JSON data and created {len(platform_data)} platform charts")
        print(f"Platforms processed: {list(platform_data.keys())}")
        
        # # Display summary of created charts
        # for platform, info in platform_data.items():
        #     print(f"\n{platform}:")
        #     for i, title in enumerate(info['figure_titles']):
        #         print(f"  - {title} ({info['chart_types'][i]} chart)")
        
        return platform_data, campaign_info

    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON format - {e}")
    except Exception as e:
        print(f"Error processing data: {e}")

if __name__ == "__main__":
    main()