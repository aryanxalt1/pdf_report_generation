import functools
import re
import logging
import numpy as np
from typing import Callable, Dict, List, Any, Optional, Tuple, Union
import pandas as pd
import matplotlib.pyplot as plt
import json
from datetime import datetime, timezone
from config import *
import os

###########################################################
################     Exception handler   ##################
###########################################################
# Ensure the logs directory exists
os.makedirs("logs", exist_ok=True)

# Create a timestamped log filename
log_filename = datetime.now().strftime("logs/app_%Y-%m-%d_%H-%M-%S.log")

# Create FileHandler with write mode
file_handler = logging.FileHandler(log_filename, mode='w')

# Set formatter
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
file_handler.setFormatter(formatter)

# Get the root logger
logger = logging.getLogger()
logger.setLevel(logging.ERROR)
logger.addHandler(file_handler)

def handle_exception(
    return_on_error: Any = None,
    exceptions: Union[Exception, Tuple[Exception, ...]] = Exception,
    log_level: str = "error",
    custom_message: Optional[str] = None,
    reraise: bool = False,
    callback: Optional[Callable] = None,
    silence_errors: bool = False
):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except exceptions as e:
                func_name = func.__name__
                message_prefix = custom_message or f"Function '{func_name}'"
                error_msg = f"{message_prefix} failed: {str(e)}"

                if not silence_errors:
                    log_func = getattr(logger, log_level.lower(), logger.error)
                    log_func(error_msg)

                    if log_level.lower() in ["error", "critical"]:
                        logger.exception(f"Full traceback for {func_name}:")

                if callback:
                    try:
                        callback(e, func, args, kwargs)
                    except Exception as callback_error:
                        logger.error(f"Callback function failed: {callback_error}")

                if reraise:
                    raise

                return return_on_error
        return wrapper
    return decorator

###########################################################
################       General utils    ###################
###########################################################
def generate_fle_name(campaign_name):
    # return f"{campaign_name.replace(' ', '_').lower()}_{datetime.now(timezone.utc).strftime('%d_%b_%Y_%H_%M')}_report.pdf"
    return f"{campaign_name.replace(' ', '_').lower()}_{datetime.now(timezone.utc).strftime('%d_%b_%Y')}_report.pdf"

def load_json_data(file_path: str) -> Dict[str, Any]:
    """Load JSON data from file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def add_insights_and_actions(platform_data,json_data):
    for platform_name in platform_data.keys():
            platform_key = platform_name.lower()
            if platform_key in json_data and 'insights' in json_data[platform_key]:
                platform_data[platform_name]['insights'] = json_data[platform_key]['insights']
            if platform_key in json_data and 'actions' in json_data[platform_key]:
                platform_data[platform_name]['actions'] = json_data[platform_key]['actions']
    if "html_insights_and_actions" in json_data:
        platform_data['html_insights_and_actions'] = json_data["html_insights_and_actions"]
    if "campaign_level" in json_data:
        platform_data['campaign_level'] = json_data['campaign_level']
        
    #return platform data with insights and actions added
    return platform_data

def gather_platform_wise_data(data: Dict[str, Any]) -> Dict[str, Dict[str, list]]:
    platforms = ["facebook","instagram","google","youtube", "snapchat", "tiktok", "twitter","html_insights_and_actions"]
    required_data = {}

    for platform in platforms:
        insights, actions = [], []
        platform_data = data.get(platform, {})

        for category, items in platform_data.items():
            if isinstance(items, list):  # could be list of dicts OR list of strings
                for item in items:
                    if isinstance(item, dict):  # dict with keys
                        insights.append(item.get("insight"))
                        actions.append(item.get("action"))
                    elif isinstance(item, str):  # plain string (HTML case)
                        if "insight" in category:
                            insights.append(item)
                        elif "action" in category:
                            actions.append(item)
            elif isinstance(items, dict):  # single dict
                insights.append(items.get("insight"))
                actions.append(items.get("action"))

        required_data[platform] = {
            "insights": [i for i in insights if i],
            "actions": [a for a in actions if a]
        }

    return required_data

def trim_display_name(name: str) -> str:
    """Trim display_name values depending on category (Mobile App, Website, YouTube Video)."""
    if not isinstance(name, str):
        return name

    if name.startswith("Mobile App:"):
        # Remove prefix and (Google Play)
        name = name.replace("Mobile App:", "").strip()
        name = name.replace("(Google Play)", "").strip()
        # Keep only App Name (ignore publisher after 'by')
        name = name.split("by")[0].strip()
        name = re.sub(r",?\s*by.*$", "", name).strip()
        return name

    # Case 2: Website
    if name.startswith("Website:"):
        # Extract domain only
        url = name.replace("Website:", "").strip()
        domain = re.sub(r"^https?://", "", url)  # remove http/https
        domain = domain.split("/")[0]  # keep only domain
        return domain

    # Case 3: YouTube Video
    if name.startswith("YouTube Video:"):
        name = name.replace("YouTube Video:", "").strip()
        # Keep only title (before first "|")
        title = name.split("|")[0].strip()
        return title

    return name

def merge_performance_and_insights_data(performance_data: dict, insights_data: dict) -> dict:
    """
    Merge insights and actions into the performance data for each platform,
    and also keep campaign-level insights/actions.
    """
    merged_data = performance_data.copy()

    for platform, data in insights_data.items():
        if platform == "html_insights_and_actions":
            # Add campaign-level insights and actions separately
            merged_data["html_insights_and_actions"] = {
                "insights": data.get("insights", []),
                "actions": data.get("actions", []),
            }
        elif platform in merged_data:
            # Add insights/actions inside each platform
            merged_data[platform]["insights"] = data.get("insights", [])
            merged_data[platform]["actions"] = data.get("actions", [])
        else:
            # If platform is only in insights_data (like instagram, youtube)
            merged_data[platform] = {
                "insights": data.get("insights", []),
                "actions": data.get("actions", []),
            }
###########################################################
#################     Dataframe utils   ###################
###########################################################
def sort_and_limit(df: pd.DataFrame, limit: int = 10, sort_col: str = "ctr") -> pd.DataFrame:
    # print("inside sort and limit")
    if sort_col in df.columns and len(df) > limit:
        df = df.sort_values(by=sort_col, ascending=False)#.head(10)
    # print("returned from sortinggg")
    return df.round(2)

def filter_columns(df: pd.DataFrame, required_cols: List[str], cat_cols: List[str]) -> pd.DataFrame:
    """
    Keep required columns and only those categorical columns that exist in the dataframe.
    
    Args:
        df (pd.DataFrame): Input dataframe
        required_cols (List[str]): Columns that must be included (if available)
        cat_cols (List[str]): Optional categorical columns to include if present
    
    Returns:
        pd.DataFrame: Filtered dataframe with selected columns
    """
    # Include required + available categorical columns
    final_cols = [col for col in cat_cols if col in df.columns] + required_cols 
    # Safeguard: only keep those actually in dataframe
    final_cols = [col for col in final_cols if col in df.columns]
    
    return df[final_cols]

###########################################################
############     Platform data processing utils   #########
###########################################################
def process_meta_json(facebook_data: Dict[str, Any], sort_col: str = "ctr", limit: int = 5) -> Dict[str, pd.DataFrame]:
    """Process Facebook JSON data into DataFrames"""
    dataframes = {}
    
    numeric_cols = ['clicks', 'cpc', 'ctr', 'impressions', 'reach', 'spend', 'frequency']

    for data_key,data in facebook_data.items():
        """Helper to create, clean, filter, and sort dataframe."""
        if data_key in ["insights", "actions"]:
            continue
        if data_key in facebook_data:
            df = pd.DataFrame(data)
            # Convert numerics
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            # Sort & limit
            df = sort_and_limit(df, limit=limit, sort_col=sort_col)
            # Filter columns
            df = filter_columns(df, meta_required_columns, meta_categorical_cols)
            dataframes[data_key] = df
    return dataframes

def process_tiktok_json(tiktok_data: Dict[str, Any], sort_col: str = "ctr", limit: int = 5) -> Dict[str, pd.DataFrame]:
    """Process TikTok JSON data into DataFrames"""
    dataframes = {}
    
    numeric_cols = ['clicks','conversion','spend','cpc','ctr','impressions','cost_per_result']
    
    for data_key, data in tiktok_data.items():
        if data_key in ["insights", "actions"]:
            continue
        df = pd.DataFrame(data)
        # Convert numeric columns
        for col in tiktok_required_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        # Filter required columns
        df = filter_columns(df, tiktok_required_columns, tiktok_categorical_cols)
        # Sort & limit
        df = sort_and_limit(df, limit=limit, sort_col=sort_col)
        dataframes[data_key] = df
    
    return dataframes

def process_twitter_json(twitter_data: Dict[str, Any], sort_col: str = "ctr", limit: int = 5) -> Dict[str, pd.DataFrame]:
    """Process Twitter JSON data into DataFrames"""
    dataframes = {}
    
    numeric_cols = ['impressions', 'clicks', 'ctr', 'spend', 'cpc']
    
    for data_key, data in twitter_data.items():
        if data_key in ["insights", "actions"]:
            continue
        df = pd.DataFrame(data)
        # Convert numeric columns
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        # Filter required columns
        df = filter_columns(df, twitter_required_columns, twitter_categorical_cols)
        # Sort & limit
        df = sort_and_limit(df, limit=limit, sort_col=sort_col)
        dataframes[data_key] = df
    
    return dataframes

def process_snapchat_json(snapchat_data: Dict[str, Any], sort_col: str = "ctr", limit: int = 5) -> Dict[str, pd.DataFrame]:
    """Process Snapchat JSON data into DataFrames"""
    dataframes = {}
    
    numeric_cols = ['impressions', 'clicks', 'ctr', 'spend', 'cpc','swipes']
    
    for data_key, data in snapchat_data.items():
        if data_key in ["insights", "actions"]:
            continue

        df = pd.DataFrame(data)
        # Convert numeric columns
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        # Filter required columns
        df = filter_columns(df, snapchat_required_columns, snapchat_categorical_cols)
        # Sort & limit
        df = sort_and_limit(df, limit=limit, sort_col=sort_col)
        dataframes[data_key] = df
    
    return dataframes

def process_google_json(google_data: Dict[str, Any], sort_col: str = "ctr", limit: int = 5) -> Dict[str, pd.DataFrame]:
    dataframes = {}
    
    numeric_cols = ['impressions', 'clicks', 'ctr', 'spend', 'cpc']
    
    for data_key, data in google_data.items():
        if data_key in ["insights", "actions"]:
            continue

        df = pd.DataFrame(data)
        # Convert numeric columns
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        if "display_name" in df.columns:
            df["display_name"] = df["display_name"].apply(trim_display_name)
        # Filter required columns
        df = filter_columns(df, google_required_columns, google_categorical_cols)
        # Sort & limit
        df = sort_and_limit(df, limit=limit, sort_col=sort_col)
        dataframes[data_key] = df
    
    return dataframes    

@handle_exception()
def process_platform_json_data(json_data: Dict[str, Any], metric='ctr') -> Dict[str, Dict[str, pd.DataFrame]]:
    """Process JSON data for multiple platforms"""
    platform_dataframes = {}
    
    if 'facebook' in json_data:
        dataframes = process_meta_json(json_data['facebook'],sort_col=metric)
        if dataframes:
            platform_dataframes['facebook'] = dataframes

    if 'tiktok' in json_data:
        dataframes = process_tiktok_json(json_data['tiktok'],sort_col=metric)
        if dataframes:
            # print(f"TikTok dataframes : {dataframes}")
            platform_dataframes['tiktok'] = dataframes
    
    if 'snapchat' in json_data:
        dataframes=process_snapchat_json(json_data['snapchat'],sort_col=metric)
        if dataframes:
            platform_dataframes['snapchat'] = dataframes

    if "twitter" in json_data:
        dataframes = process_twitter_json(json_data['twitter'],sort_col=metric)
        if dataframes:
            # print(f"Twitter dataframes : {dataframes}")
            platform_dataframes["twitter"] =dataframes
    
    if "instagram" in json_data:
        dataframes = process_meta_json(json_data["instagram"],sort_col=metric)
        if dataframes:
            platform_dataframes["instagram"] = dataframes
    
    if "google" in json_data:
        dataframes = process_google_json(json_data["google"],sort_col=metric)
        if dataframes:
            platform_dataframes["google"] = dataframes

    if "youtube" in json_data:
        dataframes = process_google_json(json_data["youtube"],sort_col=metric)
        if dataframes:
            platform_dataframes["youtube"] = dataframes
    
    
    # Add processing for other platforms (Snapchat, TikTok, etc.) as needed
    # This structure allows for easy extension
    
    return platform_dataframes

###########################################################
#################   Graph plotting utils  #################
###########################################################
def detect_chart_columns(df: pd.DataFrame,metric = 'ctr') -> Dict[str, str]:
    """Automatically detect appropriate columns for chart creation"""
    chart_config = {}
    
    # Common categorical columns (x-axis candidates)
    categorical_candidates = ['age','time_slot',"age_range",'gender','display_name','device','placement','regional_data', 
                            'region', 'platform_position', 'device_platform', 
                            'interest_category_name', 'country', 'operating_system',
                            'interest', 'age_bucket', 'segment_name', 'country_code', 
                            'platform', 'language', 'interests', 'locations', 
                            'platforms', 'lifestyle_category',"AGE","GENDER",
                            "INTERESTS","LANGUAGES","LOCATIONS","PLATFORMS","hour"]
    
    twitter=["AGE","GENDER","INTERESTS","LANGUAGES","LOCATIONS","PLATFORMS"]
    google=['display_name','age_range','device','gender','time_slot']
    
    # Common metric columns (y-axis candidates)
    metric_candidates = ['ctr', 'cpc', 'clicks', 'impressions', 'spend', 'reach', 
                        'conversions', 'cost', 'swipes']
    
    # Priority mapping for grouped charts (age-related as primary x-axis)
    age_columns = ['age', 'age_bucket', 'AGE']
    gender_columns = ['gender', 'GENDER']
    
    # Find categorical columns
    available_cats = [col for col in categorical_candidates if col in df.columns]
    
    # Check for age + gender combination for grouped charts
    age_col = next((col for col in age_columns if col in available_cats), None)
    gender_col = next((col for col in gender_columns if col in available_cats), None)
    
    if age_col and gender_col:
        chart_config['x_column'] = age_col
        chart_config['grouped_col'] = gender_col
        chart_config['chart_style'] = 'grouped'
    else:
        # Find single categorical column
        for col in categorical_candidates:
            if col in df.columns:
                chart_config['x_column'] = col
                break
    
    # Find metric column (prefer CTR if available)
    if metric in df.columns:
        chart_config['y_column'] = metric
    else:
        for col in metric_candidates:
            if col in df.columns:
                chart_config['y_column'] = col
                break
    
    return chart_config

def determine_chart_type(df: pd.DataFrame, x_column: str, chart_config: Dict) -> str:
    """Determine the best chart type based on data characteristics"""
    if chart_config.get('chart_style') == 'grouped':
        return 'grouped_bar'
    
    if x_column in df.columns:
        unique_values = df[x_column].nunique()
        # Use pie chart for categorical data with few categories (2-5)
        if unique_values <= 3:
            return 'pie'
        # Use bar chart for everything else
        else:
            return 'bar'
    return 'bar' 

def create_grouped_bar_chart(df: pd.DataFrame, x_col: str, y_col: str, grouped_col: str, 
                           palette: str = 'modern_blues', title: str = None, top_n=None) -> Tuple[plt.Figure, plt.Axes]:
    """Create grouped bar chart with modern styling"""
    
    # 🔹 Take only first n records if requested
    if top_n is not None and top_n > 0:
        df = df.head(top_n)
    
    # Color palettes
    # Color palettes
    color_palettes = {
        'modern_blues': ['#1f77b4', '#aec7e8', '#ff7f0e', '#ffbb78', '#2ca02c'],
        'emerald_tones': ['#e41a1c', '#377eb8', '#4daf4a', '#984ea3', '#ff7f00'],
        'purple_gradient': ['#ffd1dc', '#c1e1c1', '#fef3bd', '#a3d2ca', '#ffb347'],
        'ocean_breeze': ['#ff6ec7', '#ffde59', '#3df4f4', '#00ff9f', '#ff3c38'],
        'warm_sunset': ['#FF6B6B', '#FF5252', '#F44336', '#E53935'],
        'professional': ['#d73027', '#4575b4', '#91bfdb', '#fdae61', '#a6d96a']
        }
    
    colors = color_palettes.get(palette, color_palettes['modern_blues'])
    
    # Prepare data for grouped bar chart
    grouped_data = df.groupby([x_col, grouped_col])[y_col].mean().unstack(fill_value=0)
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Get unique groups and x categories
    groups = grouped_data.columns
    x_categories = grouped_data.index
    
    # Set width of bars and positions
    bar_width = 0.35
    x_pos = np.arange(len(x_categories))
    
    # Create bars for each group
    for i, group in enumerate(groups):
        values = grouped_data[group].values
        bars = ax.bar(x_pos + i * bar_width, values, bar_width, 
                     label=group, color=colors[i % len(colors)], 
                     alpha=0.8, edgecolor='white', linewidth=1)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            if pd.notna(height) and height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.3f}' if height < 1 else f'{height:.0f}',
                       ha='center', va='bottom', fontsize=16, fontweight='bold')
    
    # Customize the chart
    ax.set_xlabel(x_col.replace('_', ' ').title(), labelpad=20)
    ax.set_ylabel(y_col.upper(), labelpad=20)
    ax.set_xticks(x_pos + bar_width / 2)
    ax.set_xticklabels(x_categories)
    ax.legend(title=grouped_col.replace('_', ' ').title(), loc='upper right')
    
    # Styling
    ax.set_facecolor('#FAFAFA')
    ax.grid(True, alpha=0.3, axis='y')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    if title:
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
    
    plt.tight_layout()
    return fig, ax

def create_enhanced_bar_chart(df: pd.DataFrame, x_col: str, y_col: str, 
                            palette: str = 'modern_blues', title: str = None, top_n=None) -> Tuple[plt.Figure, plt.Axes]:
    """Create enhanced bar chart with modern styling"""
    
    # 🔹 Take only first n records if requested
    if top_n is not None and top_n > 0:
        df = df.head(top_n)

    # Color palettes
    color_palettes = {
        'modern_blues': ['#1f77b4', '#aec7e8', '#ff7f0e', '#ffbb78', '#2ca02c'],
        'emerald_tones': ['#e41a1c', '#377eb8', '#4daf4a', '#984ea3', '#ff7f00'],
        'purple_gradient': ['#ffd1dc', '#c1e1c1', '#fef3bd', '#a3d2ca', '#ffb347'],
        'ocean_breeze': ['#ff6ec7', '#ffde59', '#3df4f4', '#00ff9f', '#ff3c38'],
        'warm_sunset': ['#FF6B6B', '#FF5252', '#F44336', '#E53935'],
        'professional': ['#d73027', '#4575b4', '#91bfdb', '#fdae61', '#a6d96a']
        }
    
    # Get single color from palette
    colors = color_palettes.get(palette, color_palettes['modern_blues'])
    # single_color = colors[0]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Create bar chart with single color
    bars = ax.bar(df[x_col], df[y_col], color=colors, alpha=0.8, edgecolor='white', linewidth=1)
    
    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        if pd.notna(height):
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.3f}' if height < 1 else f'{height:.0f}',
                   ha='center', va='bottom', fontsize=16, fontweight='bold')
    
    # Styling
    ax.set_facecolor('#FAFAFA')
    ax.grid(True, alpha=0.3, axis='y')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    if title:
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
    
    plt.tight_layout()
    return fig, ax

def create_pie_chart(df: pd.DataFrame, x_col: str, y_col: str, 
                    palette: str = 'modern_blues', title: str = None) -> plt.Figure:
    """Create pie chart with multiple colors, ignoring zero values"""
    # Color palettes
    color_palettes = {
        'modern_blues': ['#4A90E2', '#357ABD', '#2C5F96', '#1E4570', '#5B9BD5'],
        'emerald_tones': ['#50C878', '#45B868', '#3AA858', '#2F9848', '#66D98A'],
        'purple_gradient': ['#8B5FBF', '#7A4FB5', '#693FAB', '#582FA1', '#9C6FD1'],
        'ocean_breeze': ['#4FA8C5', '#459CB8', '#3B90AB', '#31849E', '#5BB2D7'],
        'warm_sunset': ['#FF6B6B', '#FF5252', '#F44336', '#E53935', '#FF7D7D'],
        'professional': ['#34495E', '#2C3E50', '#566573', '#5D6D7E', '#485F70']
    }

    colors = color_palettes.get(palette, color_palettes['modern_blues'])

    # 🔹 Filter out rows where y_col == 0
    df_filtered = df[df[y_col] > 0].reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(8, 8))

    # Create pie chart only with non-zero values
    wedges, texts, autotexts = ax.pie(
        df_filtered[y_col], 
        labels=df_filtered[x_col], 
        autopct='%1.1f%%',
        colors=colors[:len(df_filtered)],  # trim colors to match categories
        startangle=90, 
        explode=[0.05] * len(df_filtered)
    )

    # Styling
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')

    if title:
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)

    plt.tight_layout()
    return fig

def should_create_chart(df, x_column):
    """Helper function to check if chart should be created"""
    return (
        x_column in df.columns
        and len(df) > 0
        and df[x_column].nunique() > 1
    )

@handle_exception()
def prepare_data_with_plots(platform_dataframes: Dict[str, Dict[str, pd.DataFrame]],metric) -> Dict[str, Any]:
    """Create charts dynamically from processed JSON data"""
    
    platform_data = {}
    
    # Set matplotlib parameters
    plt.rcParams.update({
        'axes.titlesize': 16,
        'font.size': 16,
        'axes.labelsize': 18,
        'xtick.labelsize': 18,
        'ytick.labelsize': 18,
        'figure.facecolor': 'white',
        'axes.facecolor': '#FAFAFA'
    })
    
    for platform_name, dataframes in platform_dataframes.items():
        
        platform_info = {
            'dataframes': [],
            'df_titles': [],
            'figures': [],
            'figure_titles': [],
        }
        
        for df_name, df in dataframes.items():
            # print(f"platform_name : {platform_name} df : {df_name},")
                
            # Detect appropriate columns and chart type
            chart_config = detect_chart_columns(df,metric=metric)
            

            #columns
            x_col = chart_config.get('x_column')
            y_col = chart_config.get('y_column')
            grouped_col = chart_config.get('grouped_col')

            if not x_col or not y_col:
                print(f"platform-name : {platform_name} skipped dataframe {df_name} because of chart_config : {chart_config}")
                print(f"Columns : {df.columns}")
                continue

            # titles
            if grouped_col:
                fig_title = f"{x_col.replace('_', ' ').title()} and {grouped_col.title()}-wise {y_col.upper()} plot"
                df_title = f"Performance by {x_col.replace('_', ' ').title()} and {grouped_col.replace('_', ' ').title()}"
            else:
                fig_title = f"{x_col.replace('_', ' ').title()}-wise {y_col.upper()} plot"
                df_title = f"Performance by {x_col.replace('_', ' ').title()}"

            fig = None

            if should_create_chart(df,x_col):
                # print(f"platform-name : {platform_name} skipped dataframe: {df_name} because create chart returned:false")            
            
                chart_type = determine_chart_type(df, x_col,chart_config=chart_config)
                

                
                # Choose palette based on platform and chart type
                palette_map = {
                    'facebook': ['modern_blues', 'purple_gradient', 'emerald_tones'],
                    'snapchat': ['ocean_breeze', 'modern_blues', 'emerald_tones'],
                    'tiktok': ['purple_gradient', 'warm_sunset', 'ocean_breeze', 'professional', 'modern_blues'],
                    'google_ads': ['emerald_tones', 'purple_gradient'],
                    'linkedin': ['warm_sunset']
                }
                
                palettes = palette_map.get(platform_name, ['modern_blues'])
                palette_idx = len(platform_info['figures']) % len(palettes)
                palette = palettes[palette_idx]
                
                # Create chart
                if chart_type == 'pie':
                    fig = create_pie_chart(df, x_col, y_col, palette=palette)
                elif chart_type == 'grouped_bar':
                    fig,ax= create_grouped_bar_chart(df,x_col=x_col,y_col=y_col,grouped_col=grouped_col,palette=palette,top_n=5)

                    ax.set_xlabel(x_col.replace('_', ' ').title(), labelpad=20)
                    ax.set_ylabel(y_col.upper(), labelpad=20)

                    if df[x_col].astype(str).str.len().max() > 10:
                        ax.tick_params(axis='x', rotation=45)
                        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')

                else:  # bar chart
                    fig, ax = create_enhanced_bar_chart(df, x_col, y_col, palette=palette,top_n=5)

                    ax.set_xlabel(x_col.replace('_', ' ').title(), labelpad=20)
                    ax.set_ylabel(y_col.upper(), labelpad=20)
                    
                    # Handle x-axis rotation for long labels
                    if df[x_col].astype(str).str.len().max() > 10:
                        ax.tick_params(axis='x', rotation=45)
                        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
            
            # Store chart information
            platform_info['dataframes'].append(df)
            platform_info['df_titles'].append(df_title)
            platform_info['figures'].append(fig)
            platform_info['figure_titles'].append(fig_title)
        
        # Add the platform data in the main data
        if platform_info['dataframes']:
            platform_data[platform_name.title()] = platform_info
    
    return platform_data

