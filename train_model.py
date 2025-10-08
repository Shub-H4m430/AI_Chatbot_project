import json
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.utils import shuffle
from sklearn.metrics import classification_report, confusion_matrix
import os

def load_training_data(filepath='training_data.json'):
    """Load and validate training data."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Error: '{filepath}' not found. Please create it with your training data.")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if not data:
        raise ValueError("Training data is empty!")
    
    return data

def prepare_data(data):
    """Extract and shuffle texts and intents."""
    texts = [item['text'].lower().strip() for item in data]
    intents = [item['intent'] for item in data]
    
    # Shuffle for better training
    texts, intents = shuffle(texts, intents, random_state=42)
    
    return texts, intents

def print_data_statistics(texts, intents):
    """Print useful statistics about the training data."""
    print("\n" + "="*60)
    print("TRAINING DATA STATISTICS")
    print("="*60)
    print(f"Total samples: {len(texts)}")
    print(f"Unique intents: {len(set(intents))}")
    print("\nSamples per intent:")
    
    from collections import Counter
    intent_counts = Counter(intents)
    for intent, count in sorted(intent_counts.items()):
        print(f"  {intent}: {count} samples")
    print("="*60 + "\n")

def create_pipeline():
    """Create an optimized ML pipeline for intent classification."""
    return Pipeline([
        ('vectorizer', TfidfVectorizer(
            lowercase=True,
            stop_words='english',
            ngram_range=(1, 3),  # Capture unigrams, bigrams, and trigrams
            max_df=0.85,  # Ignore terms in more than 85% of documents
            min_df=1,  # Must appear in at least 1 document
            sublinear_tf=True,  # Use log-scale term frequency
            max_features=5000  # Limit vocabulary size
        )),
        ('classifier', LogisticRegression(
            C=10.0,  # Regularization strength
            solver='lbfgs',
            class_weight='balanced',  # Handle imbalanced classes
            max_iter=2000,  # Increased iterations
            random_state=42
        ))
    ])

def evaluate_model(pipeline, X_train, X_test, y_train, y_test):
    """Evaluate model performance with detailed metrics."""
    print("\n" + "="*60)
    print("MODEL EVALUATION")
    print("="*60)
    
    # Cross-validation on training data
    cv_scores = cross_val_score(pipeline, X_train, y_train, cv=3, scoring='accuracy')
    print(f"\nCross-validation scores: {cv_scores}")
    print(f"Mean CV accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
    
    # Test set performance
    train_score = pipeline.score(X_train, y_train)
    test_score = pipeline.score(X_test, y_test)
    
    print(f"\nTraining accuracy: {train_score:.4f}")
    print(f"Test accuracy: {test_score:.4f}")
    
    # Detailed classification report
    y_pred = pipeline.predict(X_test)
    print("\nDetailed Classification Report:")
    print(classification_report(y_test, y_pred, zero_division=0))
    
    print("="*60 + "\n")
    
    return test_score

def test_sample_queries(pipeline, sample_queries):
    """Test the model with sample queries."""
    print("\n" + "="*60)
    print("TESTING SAMPLE QUERIES")
    print("="*60)
    
    for query in sample_queries:
        intent = pipeline.predict([query])[0]
        # Get confidence scores
        proba = pipeline.predict_proba([query])[0]
        confidence = max(proba)
        print(f"\nQuery: '{query}'")
        print(f"Predicted Intent: {intent}")
        print(f"Confidence: {confidence:.2%}")
    
    print("="*60 + "\n")

def main():
    """Main training workflow."""
    print("\n" + "="*60)
    print("INTENT CLASSIFIER TRAINING")
    print("="*60)
    
    # 1. Load data
    print("\nLoading training data...")
    data = load_training_data('training_data.json')
    
    # 2. Prepare data
    texts, intents = prepare_data(data)
    print_data_statistics(texts, intents)
    
    # 3. Split data for evaluation
    X_train, X_test, y_train, y_test = train_test_split(
        texts, intents, 
        test_size=0.2, 
        random_state=42,
        stratify=intents  # Maintain class distribution
    )
    
    print(f"Training samples: {len(X_train)}")
    print(f"Test samples: {len(X_test)}")
    
    # 4. Create pipeline
    print("\nCreating ML pipeline...")
    nlp_pipeline = create_pipeline()
    
    # 5. Train the model
    print("\nTraining the intent classifier...")
    nlp_pipeline.fit(X_train, y_train)
    print("✓ Training complete.")
    
    # 6. Evaluate performance
    test_score = evaluate_model(nlp_pipeline, X_train, X_test, y_train, y_test)
    
    # 7. Test with sample queries
    sample_queries = [
        "what is the schedule for monday",
        "who teaches DS",
        "email of divya surve",
        "how many credits is artificial intelligence",
        "where is the AI class held",
        "show me all professors",
        "get me notes for cloud computing"
    ]
    test_sample_queries(nlp_pipeline, sample_queries)
    
    # 8. Save the model
    model_filename = 'intent_classifier.joblib'
    joblib.dump(nlp_pipeline, model_filename)
    print(f"✓ Model saved to '{model_filename}'")
    print(f"✓ Test accuracy: {test_score:.2%}")
    print("\n" + "="*60)
    print("TRAINING COMPLETE!")
    print("="*60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()