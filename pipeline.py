"""
Loan Approval Prediction - Machine Learning Pipeline
This module implements a comprehensive machine learning solution for predicting loan approval.
It includes data preprocessing, exploratory data analysis, feature engineering, model selection,
and evaluation using multiple algorithms with cross-validation.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, 
                             f1_score, confusion_matrix, classification_report, 
                             roc_auc_score, roc_curve, auc)
import pickle
import warnings

warnings.filterwarnings("ignore")

class LoanApprovalPipeline:
    """
    Complete machine learning pipeline for loan approval prediction.
    Handles data loading, preprocessing, feature engineering, and model training.
    """
    
    def __init__(self, train_path, test_path):
        self.train_data = pd.read_csv(train_path)
        self.test_data = pd.read_csv(test_path)
        self.train_original = self.train_data.copy()
        self.test_original = self.test_data.copy()
        self.models = {}
        self.scaler = StandardScaler()
        print(f"Data loaded successfully!")
        print(f"Training set: {self.train_data.shape}")
        print(f"Test set: {self.test_data.shape}")
    
    def analyze_missing_values(self):
        """Analyze and report missing values in the dataset."""
        print("\n" + "="*60)
        print("MISSING VALUES ANALYSIS")
        print("="*60)
        
        train_missing = self.train_data.isnull().sum()
        test_missing = self.test_data.isnull().sum()
        
        missing_df = pd.DataFrame({
            'Train': train_missing,
            'Test': test_missing,
            'Train %': (train_missing / len(self.train_data) * 100).round(2),
            'Test %': (test_missing / len(self.test_data) * 100).round(2)
        })
        
        print(missing_df[missing_df['Train'] > 0])
        return missing_df
    
    def handle_missing_values(self):
        """Fill missing values using appropriate statistical methods."""
        print("\n" + "="*60)
        print("HANDLING MISSING VALUES")
        print("="*60)
        
        categorical_cols = ['Gender', 'Married', 'Dependents', 'Self_Employed', 'Credit_History', 'Property_Area']
        numerical_cols = ['LoanAmount', 'Loan_Amount_Term', 'ApplicantIncome', 'CoapplicantIncome']
        
        for col in categorical_cols:
            if self.train_data[col].isnull().any():
                mode_val = self.train_data[col].mode()[0]
                self.train_data[col].fillna(mode_val, inplace=True)
                self.test_data[col].fillna(mode_val, inplace=True)
                print(f"Filled {col}: Mode = {mode_val}")
        
        for col in numerical_cols:
            if self.train_data[col].isnull().any():
                median_val = self.train_data[col].median()
                self.train_data[col].fillna(median_val, inplace=True)
                self.test_data[col].fillna(median_val, inplace=True)
                print(f"Filled {col}: Median = {median_val:.2f}")
    
    def remove_outliers(self):
        """Remove outliers using IQR method."""
        print("\n" + "="*60)
        print("OUTLIER DETECTION AND REMOVAL")
        print("="*60)
        
        numerical_cols = ['ApplicantIncome', 'CoapplicantIncome', 'LoanAmount']
        initial_count = len(self.train_data)
        
        for col in numerical_cols:
            Q1 = self.train_data[col].quantile(0.25)
            Q3 = self.train_data[col].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 3 * IQR
            upper_bound = Q3 + 3 * IQR
            
            self.train_data = self.train_data[
                (self.train_data[col] >= lower_bound) & 
                (self.train_data[col] <= upper_bound)
            ]
            print(f"{col}: Removed {initial_count - len(self.train_data)} outliers")
            initial_count = len(self.train_data)
        
        print(f"Dataset shape after outlier removal: {self.train_data.shape}")
    
    def feature_engineering(self):
        """Create new features to improve model performance."""
        print("\n" + "="*60)
        print("FEATURE ENGINEERING")
        print("="*60)
        
        for df in [self.train_data, self.test_data]:
            df['Total_Income'] = df['ApplicantIncome'] + df['CoapplicantIncome']
            df['Income_to_Loan_Ratio'] = df['Total_Income'] / (df['LoanAmount'] + 1)
            df['Applicant_to_Coapplicant_Ratio'] = df['ApplicantIncome'] / (df['CoapplicantIncome'] + 1)
            df['EMI'] = (df['LoanAmount'] / df['Loan_Amount_Term']) * 1000
            df['Balance_Income'] = df['Total_Income'] - df['EMI']
            df['Age_Category'] = pd.cut(df['ApplicantIncome'], bins=3, labels=['Low', 'Medium', 'High'])
            df['Loan_Size_Category'] = pd.cut(df['LoanAmount'], bins=3, labels=['Small', 'Medium', 'Large'])
            
            df['Total_Income_log'] = np.log1p(df['Total_Income'])
            df['LoanAmount_log'] = np.log1p(df['LoanAmount'])
            df['ApplicantIncome_log'] = np.log1p(df['ApplicantIncome'])
            
            df['Has_Coapplicant'] = (df['CoapplicantIncome'] > 0).astype(int)
            df['Has_Dependents'] = (df['Dependents'] != '0').astype(int)
        
        print("New features created:")
        print("- Total_Income, Income_to_Loan_Ratio, Applicant_to_Coapplicant_Ratio")
        print("- EMI, Balance_Income")
        print("- Age_Category, Loan_Size_Category")
        print("- Log-transformed features (Total_Income, LoanAmount, ApplicantIncome)")
        print("- Has_Coapplicant, Has_Dependents")
    
    def encode_features(self):
        """Encode categorical variables."""
        print("\n" + "="*60)
        print("FEATURE ENCODING")
        print("="*60)
        
        label_encoders = {}
        categorical_cols = ['Gender', 'Married', 'Dependents', 'Education', 
                           'Self_Employed', 'Property_Area', 'Age_Category', 'Loan_Size_Category']
        
        for col in categorical_cols:
            if col in self.train_data.columns:
                le = LabelEncoder()
                self.train_data[col] = le.fit_transform(self.train_data[col].astype(str))
                self.test_data[col] = le.transform(self.test_data[col].astype(str))
                label_encoders[col] = le
                print(f"Encoded {col}: {dict(zip(le.classes_, le.transform(le.classes_)))}")
        
        self.label_encoders = label_encoders
    
    def prepare_features(self):
        """Prepare final feature set for modeling."""
        print("\n" + "="*60)
        print("FEATURE PREPARATION")
        print("="*60)
        
        self.X_train = self.train_data.drop(['Loan_ID', 'Loan_Status'], axis=1)
        self.y_train = self.train_data['Loan_Status'].map({'Y': 1, 'N': 0})
        
        self.X_test = self.test_data.drop('Loan_ID', axis=1)
        
        # Ensure same columns
        common_cols = list(set(self.X_train.columns) & set(self.X_test.columns))
        self.X_train = self.X_train[common_cols]
        self.X_test = self.X_test[common_cols]
        
        print(f"Features selected: {len(common_cols)}")
        print(f"Training features: {self.X_train.shape}")
        print(f"Test features: {self.X_test.shape}")
        
        return common_cols
    
    def split_data(self, test_size=0.2, random_state=42):
        """Split training data for validation."""
        self.X_train_split, self.X_val, self.y_train_split, self.y_val = train_test_split(
            self.X_train, self.y_train, test_size=test_size, random_state=random_state, stratify=self.y_train
        )
        print(f"\nData split - Train: {self.X_train_split.shape}, Val: {self.X_val.shape}")
    
    def scale_features(self):
        """Scale numerical features."""
        self.X_train_scaled = self.scaler.fit_transform(self.X_train_split)
        self.X_val_scaled = self.scaler.transform(self.X_val)
        self.X_test_scaled = self.scaler.transform(self.X_test)
    
    def train_logistic_regression(self):
        """Train Logistic Regression with hyperparameter tuning."""
        print("\n" + "="*60)
        print("LOGISTIC REGRESSION - HYPERPARAMETER TUNING")
        print("="*60)
        
        param_grid = {'C': [0.001, 0.01, 0.1, 1, 10, 100], 'max_iter': [1000, 5000]}
        lr = LogisticRegression(random_state=42, solver='lbfgs')
        grid_search = GridSearchCV(lr, param_grid, cv=5, scoring='roc_auc')
        grid_search.fit(self.X_train_scaled, self.y_train_split)
        
        best_lr = grid_search.best_estimator_
        print(f"Best parameters: {grid_search.best_params_}")
        print(f"Best CV score: {grid_search.best_score_:.4f}")
        
        self.models['Logistic Regression'] = best_lr
        return best_lr
    
    def train_random_forest(self):
        """Train Random Forest with hyperparameter tuning."""
        print("\n" + "="*60)
        print("RANDOM FOREST - HYPERPARAMETER TUNING")
        print("="*60)
        
        param_grid = {
            'n_estimators': [100, 200],
            'max_depth': [10, 15, 20],
            'min_samples_split': [5, 10]
        }
        rf = RandomForestClassifier(random_state=42, n_jobs=-1)
        grid_search = GridSearchCV(rf, param_grid, cv=5, scoring='roc_auc')
        grid_search.fit(self.X_train_split, self.y_train_split)
        
        best_rf = grid_search.best_estimator_
        print(f"Best parameters: {grid_search.best_params_}")
        print(f"Best CV score: {grid_search.best_score_:.4f}")
        
        self.models['Random Forest'] = best_rf
        return best_rf
    
    def train_gradient_boosting(self):
        """Train Gradient Boosting with hyperparameter tuning."""
        print("\n" + "="*60)
        print("GRADIENT BOOSTING - HYPERPARAMETER TUNING")
        print("="*60)
        
        param_grid = {
            'n_estimators': [100, 200],
            'learning_rate': [0.01, 0.1],
            'max_depth': [5, 7]
        }
        gb = GradientBoostingClassifier(random_state=42)
        grid_search = GridSearchCV(gb, param_grid, cv=5, scoring='roc_auc')
        grid_search.fit(self.X_train_split, self.y_train_split)
        
        best_gb = grid_search.best_estimator_
        print(f"Best parameters: {grid_search.best_params_}")
        print(f"Best CV score: {grid_search.best_score_:.4f}")
        
        self.models['Gradient Boosting'] = best_gb
        return best_gb
    
    def evaluate_models(self):
        """Evaluate all trained models on validation set."""
        print("\n" + "="*60)
        print("MODEL EVALUATION")
        print("="*60)
        
        results = {}
        
        for model_name, model in self.models.items():
            if model_name == 'Logistic Regression':
                X_data = self.X_val_scaled
            else:
                X_data = self.X_val
            
            y_pred = model.predict(X_data)
            y_pred_proba = model.predict_proba(X_data)[:, 1]
            
            accuracy = accuracy_score(self.y_val, y_pred)
            precision = precision_score(self.y_val, y_pred)
            recall = recall_score(self.y_val, y_pred)
            f1 = f1_score(self.y_val, y_pred)
            roc_auc = roc_auc_score(self.y_val, y_pred_proba)
            
            results[model_name] = {
                'Accuracy': accuracy,
                'Precision': precision,
                'Recall': recall,
                'F1-Score': f1,
                'ROC-AUC': roc_auc
            }
            
            print(f"\n{model_name}:")
            print(f"  Accuracy:  {accuracy:.4f}")
            print(f"  Precision: {precision:.4f}")
            print(f"  Recall:    {recall:.4f}")
            print(f"  F1-Score:  {f1:.4f}")
            print(f"  ROC-AUC:   {roc_auc:.4f}")
            
            print(f"\n  Classification Report:")
            print(classification_report(self.y_val, y_pred, target_names=['Rejected', 'Approved']))
        
        self.results = results
        best_model_name = max(results, key=lambda x: results[x]['ROC-AUC'])
        print(f"\n{'='*60}")
        print(f"BEST MODEL: {best_model_name} (ROC-AUC: {results[best_model_name]['ROC-AUC']:.4f})")
        print(f"{'='*60}")
        
        self.best_model_name = best_model_name
        self.best_model = self.models[best_model_name]
    
    def save_model(self, output_dir):
        """Save the best trained model and preprocessing objects."""
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        model_path = f"{output_dir}/best_model.pkl"
        scaler_path = f"{output_dir}/scaler.pkl"
        features_path = f"{output_dir}/features.pkl"
        encoders_path = f"{output_dir}/label_encoders.pkl"
        
        with open(model_path, 'wb') as f:
            pickle.dump(self.best_model, f)
        
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        
        with open(features_path, 'wb') as f:
            pickle.dump(self.X_train.columns.tolist(), f)
        
        with open(encoders_path, 'wb') as f:
            pickle.dump(self.label_encoders, f)
        
        print(f"\nModel and preprocessing objects saved to {output_dir}")
    
    def run_full_pipeline(self):
        """Execute the complete machine learning pipeline."""
        print("\n" + "="*80)
        print("LOAN APPROVAL PREDICTION - MACHINE LEARNING PIPELINE")
        print("="*80)
        
        self.analyze_missing_values()
        self.handle_missing_values()
        self.remove_outliers()
        self.feature_engineering()
        self.encode_features()
        self.prepare_features()
        self.split_data()
        self.scale_features()
        
        self.train_logistic_regression()
        self.train_random_forest()
        self.train_gradient_boosting()
        
        self.evaluate_models()
        self.save_model('/Users/asr2114/Loan-Approval-Prediction')
        
        print("\n" + "="*80)
        print("PIPELINE EXECUTION COMPLETED SUCCESSFULLY")
        print("="*80)


if __name__ == "__main__":
    train_path = '/Users/asr2114/Loan-Approval-Prediction/Loan approval prediction/trainloan.csv'
    test_path = '/Users/asr2114/Loan-Approval-Prediction/Loan approval prediction/testloan.csv'
    
    pipeline = LoanApprovalPipeline(train_path, test_path)
    pipeline.run_full_pipeline()
