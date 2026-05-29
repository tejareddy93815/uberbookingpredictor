import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
import os

class DataProcessor:
    def __init__(self):
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.feature_columns = []
        self.target_column = 'Booking Value'
        
    def load_data(self, file_path='Dataset/ncr_ride_bookings.csv'):
        """Load and return the dataset"""
        try:
            df = pd.read_csv(file_path)
            return df
        except Exception as e:
            print(f"Error loading data: {e}")
            return None
    
    def preprocess_data(self, df):
        """Preprocess the data for machine learning"""
        # Create a copy to avoid modifying original data
        data = df.copy()
        
        # Remove rows where Booking Value is null (our target)
        data = data.dropna(subset=[self.target_column])
        
        # Convert Booking Value to numeric
        data[self.target_column] = pd.to_numeric(data[self.target_column], errors='coerce')
        data = data.dropna(subset=[self.target_column])
        
        # Feature engineering
        # Convert Date and Time to datetime features
        if 'Date' in data.columns and 'Time' in data.columns:
            data['DateTime'] = pd.to_datetime(data['Date'] + ' ' + data['Time'], dayfirst=True)
            data['Hour'] = data['DateTime'].dt.hour
            data['DayOfWeek'] = data['DateTime'].dt.dayofweek
            data['Month'] = data['DateTime'].dt.month
            data['IsWeekend'] = (data['DayOfWeek'] >= 5).astype(int)
        
        # Select relevant features for modeling
        feature_cols = [
            'Vehicle Type', 'Pickup Location', 'Drop Location',
            'Avg VTAT', 'Avg CTAT', 'Ride Distance', 'Driver Ratings',
            'Customer Rating', 'Payment Method', 'Hour', 'DayOfWeek',
            'Month', 'IsWeekend'
        ]
        
        # Filter columns that exist in the data
        available_features = [col for col in feature_cols if col in data.columns]
        
        # Handle missing values
        for col in available_features:
            if data[col].dtype == 'object':
                data[col] = data[col].fillna('Unknown')
            else:
                data[col] = data[col].fillna(data[col].median())
        
        # Encode categorical variables
        categorical_cols = data[available_features].select_dtypes(include=['object']).columns
        for col in categorical_cols:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                data[col] = self.label_encoders[col].fit_transform(data[col])
            else:
                # Handle unseen categories
                unique_vals = set(data[col].unique())
                known_vals = set(self.label_encoders[col].classes_)
                new_vals = unique_vals - known_vals
                
                if new_vals:
                    # Add new categories to the encoder
                    all_vals = list(self.label_encoders[col].classes_) + list(new_vals)
                    self.label_encoders[col].classes_ = np.array(all_vals)
                
                data[col] = self.label_encoders[col].transform(data[col])
        
        # Store feature columns
        self.feature_columns = available_features
        
        # Prepare features and target
        X = data[available_features]
        y = data[self.target_column]
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        X_scaled = pd.DataFrame(X_scaled, columns=available_features)
        
        return X_scaled, y, data
    
    def prepare_test_data(self, test_df):
        """Prepare test data using fitted transformers"""
        data = test_df.copy()
        
        # Feature engineering (same as training)
        if 'Date' in data.columns and 'Time' in data.columns:
            data['DateTime'] = pd.to_datetime(data['Date'] + ' ' + data['Time'], dayfirst=True)
            data['Hour'] = data['DateTime'].dt.hour
            data['DayOfWeek'] = data['DateTime'].dt.dayofweek
            data['Month'] = data['DateTime'].dt.month
            data['IsWeekend'] = (data['DayOfWeek'] >= 5).astype(int)
        
        # Use the same feature columns as training
        available_features = [col for col in self.feature_columns if col in data.columns]
        
        # Handle missing values
        for col in available_features:
            if data[col].dtype == 'object':
                data[col] = data[col].fillna('Unknown')
            else:
                data[col] = data[col].fillna(0)  # Use 0 for test data
        
        # Encode categorical variables using fitted encoders
        categorical_cols = data[available_features].select_dtypes(include=['object']).columns
        for col in categorical_cols:
            if col in self.label_encoders:
                # Handle unseen categories by mapping them to the first class
                data[col] = data[col].apply(
                    lambda x: x if x in self.label_encoders[col].classes_ else self.label_encoders[col].classes_[0]
                )
                data[col] = self.label_encoders[col].transform(data[col])
            else:
                # If encoder doesn't exist, use 0
                data[col] = 0
        
        # Scale features using fitted scaler
        X = data[available_features]
        X_scaled = self.scaler.transform(X)
        X_scaled = pd.DataFrame(X_scaled, columns=available_features)
        
        return X_scaled
    
    def get_feature_importance_data(self, model, feature_names):
        """Get feature importance data for visualization"""
        if hasattr(model, 'feature_importances_'):
            importances = model.feature_importances_
            indices = np.argsort(importances)[::-1]
            return {
                'features': [feature_names[i] for i in indices],
                'importances': [importances[i] for i in indices]
            }
        return None
