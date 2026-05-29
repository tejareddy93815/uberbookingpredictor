from flask import render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from app import app
import pandas as pd
import numpy as np
from models import User
from data_processor import DataProcessor
from ml_models import MLModelManager
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64
import os

# Initialize global objects
data_processor = DataProcessor()
ml_manager = MLModelManager()

@app.route('/')
def index():
    return render_template('index.html')

# Admin routes
@app.route('/admin/signup', methods=['GET', 'POST'])
def admin_signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        user = User.create_user(username, email, password, 'admin')
        if user:
            flash('Admin account created successfully!', 'success')
            return redirect(url_for('admin_login'))
        else:
            flash('Username or email already exists!', 'error')
    
    return render_template('admin_signup.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.authenticate(username, password)
        if user and user.user_type == 'admin':
            login_user(user)
            return redirect(url_for('admin_home'))
        else:
            flash('Invalid credentials or not an admin account!', 'error')
    
    return render_template('admin_login.html')

@app.route('/admin/home')
@login_required
def admin_home():
    if current_user.user_type != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('index'))
    
    # Load basic statistics
    df = data_processor.load_data()
    stats = {}
    if df is not None:
        stats = {
            'total_bookings': len(df),
            'completed_rides': len(df[df['Booking Status'] == 'Completed']),
            'avg_booking_value': df['Booking Value'].mean() if 'Booking Value' in df.columns else 0,
            'total_distance': df['Ride Distance'].sum() if 'Ride Distance' in df.columns else 0
        }
    
    return render_template('admin_home.html', stats=stats)

@app.route('/admin/eda')
@login_required
def admin_eda():
    if current_user.user_type != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('index'))
    
    # Load and analyze data
    df = data_processor.load_data()
    if df is None:
        flash('Error loading data!', 'error')
        return render_template('admin_eda.html', plots={})
    
    plots = generate_eda_plots(df)
    return render_template('admin_eda.html', plots=plots)

@app.route('/admin/rating')
@login_required
def admin_rating():
    if current_user.user_type != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('index'))
    
    # Load data and train models if necessary
    df = data_processor.load_data()
    if df is None:
        flash('Error loading data!', 'error')
        return render_template('admin_rating.html', results={})
    
    # Always preprocess data for training/retraining
    X, y, _ = data_processor.preprocess_data(df)
    if len(X) == 0 or len(y) == 0:
        flash('No valid data available for training!', 'error')
        return render_template('admin_rating.html', results={})
    
    # Sample data if too large to prevent memory issues
    if len(X) > 10000:
        from sklearn.utils import resample
        X_sampled, y_sampled = resample(X, y, n_samples=10000, random_state=42, stratify=None)
        flash(f'Using a sample of 10,000 records for training (original: {len(X)} records)', 'info')
        X, y = X_sampled, y_sampled
    
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train models (this will load existing models if they exist, or train new ones)
    results = ml_manager.train_models(X_train, X_test, y_train, y_test)
    
    if not results:
        flash('Error training models!', 'error')
        return render_template('admin_rating.html', results={})
    
    flash(f'Successfully trained/loaded {len(results)} regression models!', 'success')
    return render_template('admin_rating.html', results=results, models=ml_manager.get_available_models())

@app.route('/admin/model_details/<model_name>')
@login_required
def admin_model_details(model_name):
    if current_user.user_type != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('index'))
    
    # Generate plots for the specific model
    if model_name in ml_manager.model_results:
        result = ml_manager.model_results[model_name]
        scatter_plot, residual_plot = ml_manager.generate_plots(model_name)
        
        return render_template('admin_model_details.html', 
                             model_name=model_name,
                             result=result,
                             scatter_plot=scatter_plot,
                             residual_plot=residual_plot)
    else:
        flash('Model not found!', 'error')
        return redirect(url_for('admin_rating'))

# User routes
@app.route('/user/signup', methods=['GET', 'POST'])
def user_signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        user = User.create_user(username, email, password, 'user')
        if user:
            flash('User account created successfully!', 'success')
            return redirect(url_for('user_login'))
        else:
            flash('Username or email already exists!', 'error')
    
    return render_template('user_signup.html')

@app.route('/user/login', methods=['GET', 'POST'])
def user_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.authenticate(username, password)
        if user and user.user_type == 'user':
            login_user(user)
            return redirect(url_for('user_prediction'))
        else:
            flash('Invalid credentials or not a user account!', 'error')
    
    return render_template('user_login.html')

@app.route('/user/prediction', methods=['GET', 'POST'])
@login_required
def user_prediction():
    if current_user.user_type != 'user':
        flash('Access denied!', 'error')
        return redirect(url_for('index'))
    
    # Load models if not already loaded
    ml_manager.load_existing_models()
    available_models = ml_manager.get_available_models()
    
    prediction_result = None
    
    if request.method == 'POST':
        model_name = request.form.get('model_name')
        if model_name == 'Greedy Tree':
            model_name = 'Gradient Boosting'
        if 'batch_file' in request.files and request.files['batch_file'].filename:
            # Batch prediction only
            file = request.files['batch_file']
            try:
                test_df = pd.read_csv(file)
                
                # Ensure data processor is fitted by loading and preprocessing training data
                if not hasattr(data_processor.scaler, 'scale_') or data_processor.scaler.scale_ is None:
                    # Load and preprocess training data to fit the scaler
                    train_df = data_processor.load_data()
                    if train_df is not None:
                        X_train, y_train, _ = data_processor.preprocess_data(train_df)
                        flash('Data processor initialized for prediction.', 'info')
                    else:
                        raise Exception("Could not load training data to initialize data processor")
                
                X_test = data_processor.prepare_test_data(test_df)
                predictions = ml_manager.predict_batch(model_name, X_test)
                
                # Create results dataframe
                results_df = test_df.copy()
                results_df['Predicted_Booking_Value'] = predictions
                
                # Store results in session for download
                from flask import session
                import uuid
                result_id = str(uuid.uuid4())
                session[f'batch_results_{result_id}'] = {
                    'data': results_df.to_csv(index=False),
                    'model': model_name,
                    'filename': f'predictions_{model_name.replace(" ", "_").lower()}_{result_id[:8]}.csv'
                }
                
                prediction_result = {
                    'type': 'batch',
                    'model': model_name,
                    'predictions': predictions.tolist()[:10],  # Show first 10
                    'total_predictions': len(predictions),
                    'download_id': result_id
                }
                
                flash(f'Batch prediction completed successfully! {len(predictions)} predictions generated.', 'success')
                
            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'error')
        else:
            flash('Please upload a CSV file for batch prediction.', 'error')
    
    return render_template('user_prediction.html', 
                         models=available_models,
                         prediction_result=prediction_result)

@app.route('/user/download/<result_id>')
@login_required
def download_batch_results(result_id):
    if current_user.user_type != 'user':
        flash('Access denied!', 'error')
        return redirect(url_for('index'))
    
    from flask import session, make_response
    result_key = f'batch_results_{result_id}'
    
    if result_key not in session:
        flash('Download link expired or invalid!', 'error')
        return redirect(url_for('user_prediction'))
    
    result_data = session[result_key]
    
    # Create response with CSV data
    response = make_response(result_data['data'])
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename="{result_data["filename"]}"'
    
    # Clean up session data after download
    del session[result_key]
    
    return response

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully!', 'info')
    return redirect(url_for('index'))

def generate_eda_plots(df):
    """Generate EDA plots"""
    plots = {}
    
    # Set style for all plots
    plt.style.use('default')
    sns.set_palette("husl")
    
    # 1. Booking Status Distribution
    if 'Booking Status' in df.columns:
        fig, ax = plt.subplots(figsize=(10, 6))
        status_counts = df['Booking Status'].value_counts()
        bars = ax.bar(status_counts.index, status_counts.values, color='hotpink', edgecolor='black', linewidth=1)
        ax.set_title('Booking Status Distribution', fontsize=14, color='black', fontweight='bold')
        ax.set_xlabel('Booking Status', fontsize=12, color='black')
        ax.set_ylabel('Count', fontsize=12, color='black')
        ax.tick_params(colors='black')
        plt.xticks(rotation=45)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(height)}', ha='center', va='bottom', color='black')
        
        img = io.BytesIO()
        plt.savefig(img, format='png', bbox_inches='tight', facecolor='lightpink', edgecolor='black')
        img.seek(0)
        plots['booking_status'] = base64.b64encode(img.getvalue()).decode()
        plt.close()
    
    # 2. Vehicle Type Distribution
    if 'Vehicle Type' in df.columns:
        fig, ax = plt.subplots(figsize=(10, 6))
        vehicle_counts = df['Vehicle Type'].value_counts()
        bars = ax.bar(vehicle_counts.index, vehicle_counts.values, color='hotpink', edgecolor='black', linewidth=1)
        ax.set_title('Vehicle Type Distribution', fontsize=14, color='black', fontweight='bold')
        ax.set_xlabel('Vehicle Type', fontsize=12, color='black')
        ax.set_ylabel('Count', fontsize=12, color='black')
        ax.tick_params(colors='black')
        plt.xticks(rotation=45)
        
        img = io.BytesIO()
        plt.savefig(img, format='png', bbox_inches='tight', facecolor='lightpink', edgecolor='black')
        img.seek(0)
        plots['vehicle_type'] = base64.b64encode(img.getvalue()).decode()
        plt.close()
    
    # 3. Booking Value Distribution
    if 'Booking Value' in df.columns:
        booking_values = pd.to_numeric(df['Booking Value'], errors='coerce').dropna()
        if len(booking_values) > 0:
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.hist(booking_values, bins=50, color='hotpink', edgecolor='black', alpha=0.7)
            ax.set_title('Booking Value Distribution', fontsize=14, color='black', fontweight='bold')
            ax.set_xlabel('Booking Value', fontsize=12, color='black')
            ax.set_ylabel('Frequency', fontsize=12, color='black')
            ax.tick_params(colors='black')
            
            img = io.BytesIO()
            plt.savefig(img, format='png', bbox_inches='tight', facecolor='lightpink', edgecolor='black')
            img.seek(0)
            plots['booking_value_dist'] = base64.b64encode(img.getvalue()).decode()
            plt.close()
    
    # 4. Payment Method Distribution
    if 'Payment Method' in df.columns:
        payment_data = df['Payment Method'].dropna()
        if len(payment_data) > 0:
            fig, ax = plt.subplots(figsize=(8, 8))
            payment_counts = payment_data.value_counts()
            wedges, texts, autotexts = ax.pie(payment_counts.values, labels=payment_counts.index, 
                                            autopct='%1.1f%%', startangle=90,
                                            colors=['hotpink', 'lightcoral', 'pink', 'lightblue'])
            ax.set_title('Payment Method Distribution', fontsize=14, color='black', fontweight='bold')
            
            # Style the text
            for text in texts:
                text.set_color('black')
            for autotext in autotexts:
                autotext.set_color('black')
                autotext.set_fontweight('bold')
            
            img = io.BytesIO()
            plt.savefig(img, format='png', bbox_inches='tight', facecolor='lightpink', edgecolor='black')
            img.seek(0)
            plots['payment_method'] = base64.b64encode(img.getvalue()).decode()
            plt.close()
    
    return plots
