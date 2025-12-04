"""
Loan Approval Prediction - Web Application
A professional machine learning web interface for predicting loan eligibility.
Uses a Random Forest classifier trained with GridSearchCV and cross-validation.
"""

from flask import Flask, render_template, request, jsonify
import pickle
import pandas as pd
import numpy as np
import os

app = Flask(__name__)

# Load the trained model and preprocessing objects
model_path = '/Users/asr2114/Loan-Approval-Prediction/best_model.pkl'
scaler_path = '/Users/asr2114/Loan-Approval-Prediction/scaler.pkl'
features_path = '/Users/asr2114/Loan-Approval-Prediction/features.pkl'
encoders_path = '/Users/asr2114/Loan-Approval-Prediction/label_encoders.pkl'

with open(model_path, 'rb') as f:
    model = pickle.load(f)

with open(scaler_path, 'rb') as f:
    scaler = pickle.load(f)

with open(features_path, 'rb') as f:
    feature_names = pickle.load(f)

with open(encoders_path, 'rb') as f:
    label_encoders = pickle.load(f)

print("Model and preprocessing objects loaded successfully!")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.json
        
        # Create a DataFrame with the input data
        input_data = pd.DataFrame({
            'Gender': [data.get('Gender', 'Male')],
            'Married': [data.get('Married', 'Yes')],
            'Dependents': [data.get('Dependents', '0')],
            'Education': [data.get('Education', 'Graduate')],
            'Self_Employed': [data.get('Self_Employed', 'No')],
            'ApplicantIncome': [float(data.get('ApplicantIncome', 0))],
            'CoapplicantIncome': [float(data.get('CoapplicantIncome', 0))],
            'LoanAmount': [float(data.get('LoanAmount', 0))],
            'Loan_Amount_Term': [float(data.get('Loan_Amount_Term', 360))],
            'Credit_History': [float(data.get('Credit_History', 1))],
            'Property_Area': [data.get('Property_Area', 'Urban')]
        })
        
        # Feature engineering
        input_data['Total_Income'] = input_data['ApplicantIncome'] + input_data['CoapplicantIncome']
        input_data['Income_to_Loan_Ratio'] = input_data['Total_Income'] / (input_data['LoanAmount'] + 1)
        input_data['Applicant_to_Coapplicant_Ratio'] = input_data['ApplicantIncome'] / (input_data['CoapplicantIncome'] + 1)
        input_data['EMI'] = (input_data['LoanAmount'] / input_data['Loan_Amount_Term']) * 1000
        input_data['Balance_Income'] = input_data['Total_Income'] - input_data['EMI']
        input_data['Total_Income_log'] = np.log1p(input_data['Total_Income'])
        input_data['LoanAmount_log'] = np.log1p(input_data['LoanAmount'])
        input_data['ApplicantIncome_log'] = np.log1p(input_data['ApplicantIncome'])
        input_data['Has_Coapplicant'] = (input_data['CoapplicantIncome'] > 0).astype(int)
        input_data['Has_Dependents'] = (input_data['Dependents'] != '0').astype(int)
        
        # Use pd.cut for categorization (must match training pipeline)
        input_data['Age_Category'] = pd.cut(input_data['ApplicantIncome'], bins=3, labels=['Low', 'Medium', 'High'])
        input_data['Loan_Size_Category'] = pd.cut(input_data['LoanAmount'], bins=3, labels=['Small', 'Medium', 'Large'])
        
        # Encode categorical variables
        for col in label_encoders:
            if col in input_data.columns:
                try:
                    input_data[col] = label_encoders[col].transform(input_data[col].astype(str))
                except:
                    pass
        
        # Select only the features used in training
        input_data = input_data[feature_names]
        
        # Scale the features
        input_scaled = scaler.transform(input_data)
        
        # Make prediction
        prediction = model.predict(input_scaled)[0]
        probability = model.predict_proba(input_scaled)[0]
        
        # Get the index of approved class
        approved_idx = list(model.classes_).index(1) if 1 in model.classes_ else 1
        
        result = {
            'prediction': 'Approved' if prediction == 1 else 'Rejected',
            'probability_approved': float(probability[approved_idx]) * 100,
            'status': 'success',
            'risk_score': round((1 - float(probability[approved_idx])) * 100, 2)
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/about')
def about():
    return render_template('about.html')

if __name__ == '__main__':
    app.run(debug=True, port=5001, host='127.0.0.1')
