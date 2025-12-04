"""
Train and save the loan prediction model
This script processes the data and trains the logistic regression model
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
from sklearn.linear_model import LogisticRegression
import pickle
import os
import warnings

warnings.filterwarnings("ignore")

# Change to the data directory
os.chdir('/Users/asr2114/Loan-Approval-Prediction/Loan approval prediction')

# Read data
train = pd.read_csv("trainloan.csv")
test = pd.read_csv("testloan.csv")

print("Training data shape:", train.shape)
print("Test data shape:", test.shape)

# Data cleaning and preprocessing
def preprocess_data(train_df, test_df):
    # Fill missing values
    train_df['Gender'].fillna(train_df['Gender'].mode()[0], inplace=True)
    train_df['Married'].fillna(train_df['Married'].mode()[0], inplace=True)
    train_df['Dependents'].fillna(train_df['Dependents'].mode()[0], inplace=True)
    train_df['Self_Employed'].fillna(train_df['Self_Employed'].mode()[0], inplace=True)
    train_df['LoanAmount'].fillna(train_df['LoanAmount'].median(), inplace=True)
    train_df['Loan_Amount_Term'].fillna(train_df['Loan_Amount_Term'].mode()[0], inplace=True)
    train_df['Credit_History'].fillna(train_df['Credit_History'].mode()[0], inplace=True)
    
    test_df['Gender'].fillna(test_df['Gender'].mode()[0], inplace=True)
    test_df['Married'].fillna(test_df['Married'].mode()[0], inplace=True)
    test_df['Dependents'].fillna(test_df['Dependents'].mode()[0], inplace=True)
    test_df['Self_Employed'].fillna(test_df['Self_Employed'].mode()[0], inplace=True)
    test_df['LoanAmount'].fillna(test_df['LoanAmount'].median(), inplace=True)
    test_df['Loan_Amount_Term'].fillna(test_df['Loan_Amount_Term'].mode()[0], inplace=True)
    test_df['Credit_History'].fillna(test_df['Credit_History'].mode()[0], inplace=True)
    
    # Create Total Income feature
    train_df['Total_Income'] = train_df['ApplicantIncome'] + train_df['CoapplicantIncome']
    test_df['Total_Income'] = test_df['ApplicantIncome'] + test_df['CoapplicantIncome']
    
    # Log transformation for Total Income
    train_df['Total_Income_log'] = np.log(train_df['Total_Income'])
    test_df['Total_Income_log'] = np.log(test_df['Total_Income'])
    
    # EMI feature
    train_df['EMI'] = (train_df['LoanAmount'] / train_df['Loan_Amount_Term']) * 1000
    test_df['EMI'] = (test_df['LoanAmount'] / test_df['Loan_Amount_Term']) * 1000
    
    # Balance Income feature
    train_df['Balance_Income'] = train_df['Total_Income'] - train_df['EMI']
    test_df['Balance_Income'] = test_df['Total_Income'] - test_df['EMI']
    
    # Drop unnecessary columns
    train_df = train_df.drop('Loan_ID', axis=1)
    test_df = test_df.drop('Loan_ID', axis=1)
    
    return train_df, test_df

train, test = preprocess_data(train, test)

# Prepare features and target
x = train.drop('Loan_Status', axis=1)
y = train['Loan_Status']

# Convert categorical variables to numerical
x = pd.get_dummies(x)
test = pd.get_dummies(test)

# Ensure test set has same columns as training set
missing_cols = set(x.columns) - set(test.columns)
for col in missing_cols:
    test[col] = 0

# Reorder test columns to match training set
test = test[x.columns]

print("\nFeatures shape:", x.shape)
print("Target shape:", y.shape)

# Train Logistic Regression model
print("\nTraining Logistic Regression model...")
model = LogisticRegression(max_iter=1000)
model.fit(x, y)

# Get accuracy on training data
train_accuracy = model.score(x, y)
print(f"Model Training Accuracy: {train_accuracy:.4f}")

# Save model
model_path = '/Users/asr2114/Loan-Approval-Prediction/model.pkl'
with open(model_path, 'wb') as f:
    pickle.dump(model, f)
print(f"Model saved to {model_path}")

# Save feature names for later use
feature_names_path = '/Users/asr2114/Loan-Approval-Prediction/feature_names.pkl'
with open(feature_names_path, 'wb') as f:
    pickle.dump(x.columns.tolist(), f)
print(f"Feature names saved to {feature_names_path}")

print("\nModel training completed successfully!")
