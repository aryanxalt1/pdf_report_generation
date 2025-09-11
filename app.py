import json
from pdf_generator import generate_report_pdf
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="matplotlib")
# Add these lines right after your imports in utils.py
from utils import *
import time
from config import *
from flask import Flask,request, jsonify


import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend
import matplotlib.pyplot as plt
plt.ioff()  # Turn off interactive mode



app = Flask(__name__)


@app.route('/generate_report', methods=['POST'])
@handle_exception()
def generate_report():
    """Main function to process JSON data and create charts"""
    
    # Load JSON data
    json_file_path = "platform_data copy.json" 
    
    try:
        # Load JSON data
        start=time.time()

        # platforms_performance_json_data = load_json_data(json_file_path) 
        # insights_and_recommendations = load_json_data("insights_data.json")

        # Load JSON data from request
        request_data = request.get_json()

        # Validate if data exists
        if not request_data:
            return jsonify({"error": "No JSON data provided"}), 400

        # Example: Assume the request contains both platform data and insights
        platforms_performance_json_data = request_data.get("platforms_data")
        insights_and_recommendations = request_data.get("insights_data")
        campaign_info=request_data.get("campaign_info", {})



        if platforms_performance_json_data is None or insights_and_recommendations is None:
            return jsonify({"error": "Missing platform perfomance or insights data fields in JSON"}), 400

        
        gathered_insights_and_recommendations=gather_platform_wise_data(insights_and_recommendations)
        # json_data = merge_performance_and_insights_data(json_data, insights_data)

        # Process JSON data into DataFrames
        metric='ctr'  # You can change this to any metric you want to sort by
        platform_dataframes = process_platform_json_data(platforms_performance_json_data, metric=metric)
        platform_data = prepare_data_with_plots(platform_dataframes,metric=metric)

        if not platform_data:
            print("No valid platform data found.")
            return

        # campaign_info = {
        #     'campaign_name': 'Spring Sale',
        #     'customer_name':"Aryan",
        #     'brand_name': 'Amul pvt ltd',
        #     'objective': 'Traffic',
        #     'logo_path': r'images/logo.png',
        #     'platforms': list(platform_data.keys()),
        #     'start_date': '2024-03-01',
        #     'end_date': '2024-03-31'
        # }

        if campaign_info:
            campaign_info['platforms'] = list(platform_data.keys())
        else:
            return jsonify({"error": "Missing campaign_info in JSON"}), 400

        ## In insights and actions in the prepared data
        # print(f"platform data keys : {platform_data.keys()}")
        platform_data = add_insights_and_actions(platform_data=platform_data,json_data=gathered_insights_and_recommendations)

        # for platform, info in platform_data.items():
        #     print(f"\n{platform}: {info.keys()}")
                
        # Generate PDF report (assuming you have the create_multi_platform_report function)

        print("Generating PDF report...")
        file_name =generate_report_pdf(
            campaign_info=campaign_info,
            platforms_data=platform_data           
        )

        end=time.time()
        print(f"Time taken to process and generate report: {end-start}")
        print(f"Successfully processed JSON data and created {len(platform_data)} platform charts")
        print(f"Platforms processed: {list(platform_data.keys())}")
        
        # # Display summary of created charts
        # for platform, info in platform_data.items():
        #     print(f"\n{platform}:")
        #     for i, title in enumerate(info['figure_titles']):
        #         print(f"  - {title} ({info['chart_types'][i]} chart)")
        
        return jsonify({
            "message": f"Successfully processed JSON data and created {len(platform_data)} platform charts",
            "platforms_processed": list(platform_data.keys()),
            "file_name": file_name
        })

    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON format - {e}")
    except Exception as e:
        print(f"Error processing data: {e}")


if __name__ == "__main__":
    app.run(debug=True)