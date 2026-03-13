#!/usr/bin/env python3
"""
Comprehensive Model Evaluation and Comparison Script
Evaluates all 4 models and generates performance reports
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.metrics import precision_recall_fscore_support
import sys
sys.path.append('../backend')
from model_handler import BloodGroupModelHandler

class ModelEvaluator:
    def __init__(self, test_data_dir, models_dir="../models/"):
        """
        Initialize evaluator with test data and models
        """
        self.test_data_dir = test_data_dir
        self.handler = BloodGroupModelHandler(models_dir)
        self.class_labels = ['A+', 'A-', 'AB+', 'AB-', 'B+', 'B-', 'O+', 'O-']
        self.results = {}
        
    def load_test_data(self):
        """
        Load test images and their true labels
        """
        test_images = []
        true_labels = []
        
        for class_label in self.class_labels:
            class_dir = os.path.join(self.test_data_dir, class_label)
            if os.path.exists(class_dir):
                for img_file in os.listdir(class_dir):
                    if img_file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):
                        img_path = os.path.join(class_dir, img_file)
                        test_images.append(img_path)
                        true_labels.append(class_label)
        
        print(f"📊 Loaded {len(test_images)} test images")
        return test_images, true_labels
    
    def evaluate_single_model(self, model_name, test_images, true_labels):
        """
        Evaluate a single model on test data
        """
        print(f"🔍 Evaluating {model_name}...")
        
        predictions = []
        confidences = []
        
        for img_path in test_images:
            result = self.handler.predict_single_model(img_path, model_name)
            
            if 'error' in result:
                predictions.append('Unknown')
                confidences.append(0.0)
            else:
                predictions.append(result['prediction'])
                confidences.append(result['confidence'])
        
        # Calculate metrics
        accuracy = accuracy_score(true_labels, predictions)
        precision, recall, f1, support = precision_recall_fscore_support(
            true_labels, predictions, average='weighted', zero_division=0
        )
        
        # Per-class metrics
        class_report = classification_report(
            true_labels, predictions, 
            target_names=self.class_labels,
            output_dict=True,
            zero_division=0
        )
        
        # Confusion matrix
        cm = confusion_matrix(true_labels, predictions, labels=self.class_labels)
        
        return {
            'model_name': model_name,
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'predictions': predictions,
            'confidences': confidences,
            'classification_report': class_report,
            'confusion_matrix': cm.tolist(),
            'avg_confidence': np.mean(confidences)
        }
    
    def evaluate_all_models(self):
        """
        Evaluate all models and generate comprehensive report
        """
        print("🚀 Starting comprehensive model evaluation...")
        
        # Load test data
        test_images, true_labels = self.load_test_data()
        
        if len(test_images) == 0:
            print("❌ No test images found!")
            return
        
        # Evaluate each model
        for model_name in self.handler.model_configs.keys():
            if self.handler.models[model_name] is not None:
                self.results[model_name] = self.evaluate_single_model(
                    model_name, test_images, true_labels
                )
            else:
                print(f"⚠️ Skipping {model_name} - model not loaded")
        
        # Generate comparison report
        self.generate_comparison_report()
        self.plot_performance_comparison()
        self.save_results()
        
        return self.results
    
    def generate_comparison_report(self):
        """
        Generate detailed comparison report
        """
        print("\n" + "="*60)
        print("📊 MODEL PERFORMANCE COMPARISON REPORT")
        print("="*60)
        
        # Create comparison DataFrame
        comparison_data = []
        for model_name, result in self.results.items():
            comparison_data.append({
                'Model': model_name.upper(),
                'Accuracy': f"{result['accuracy']:.4f}",
                'Precision': f"{result['precision']:.4f}",
                'Recall': f"{result['recall']:.4f}",
                'F1-Score': f"{result['f1_score']:.4f}",
                'Avg Confidence': f"{result['avg_confidence']:.4f}"
            })
        
        df = pd.DataFrame(comparison_data)
        print(df.to_string(index=False))
        
        # Find best performing model
        best_model = max(self.results.keys(), 
                        key=lambda x: self.results[x]['accuracy'])
        best_accuracy = self.results[best_model]['accuracy']
        
        print(f"\n🏆 BEST PERFORMING MODEL: {best_model.upper()}")
        print(f"   Accuracy: {best_accuracy:.4f} ({best_accuracy*100:.2f}%)")
        
        # Per-class performance for best model
        print(f"\n📋 PER-CLASS PERFORMANCE ({best_model.upper()}):")
        print("-" * 40)
        
        class_report = self.results[best_model]['classification_report']
        for class_name in self.class_labels:
            if class_name in class_report:
                metrics = class_report[class_name]
                print(f"{class_name:>4}: Precision={metrics['precision']:.3f}, "
                      f"Recall={metrics['recall']:.3f}, F1={metrics['f1-score']:.3f}")
    
    def plot_performance_comparison(self):
        """
        Create comprehensive performance visualization
        """
        if not self.results:
            return
        
        # Set up the plotting style
        plt.style.use('seaborn-v0_8')
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # Extract data for plotting
        models = list(self.results.keys())
        accuracies = [self.results[m]['accuracy'] for m in models]
        precisions = [self.results[m]['precision'] for m in models]
        recalls = [self.results[m]['recall'] for m in models]
        f1_scores = [self.results[m]['f1_score'] for m in models]
        
        # Plot 1: Accuracy Comparison
        bars1 = axes[0, 0].bar(models, accuracies, color='skyblue', alpha=0.8)
        axes[0, 0].set_title('Model Accuracy Comparison', fontweight='bold')
        axes[0, 0].set_ylabel('Accuracy')
        axes[0, 0].set_ylim(0, 1)
        
        # Add value labels on bars
        for bar, acc in zip(bars1, accuracies):
            axes[0, 0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                           f'{acc:.3f}', ha='center', va='bottom', fontweight='bold')
        
        # Plot 2: Precision, Recall, F1-Score
        x = np.arange(len(models))
        width = 0.25
        
        axes[0, 1].bar(x - width, precisions, width, label='Precision', alpha=0.8)
        axes[0, 1].bar(x, recalls, width, label='Recall', alpha=0.8)
        axes[0, 1].bar(x + width, f1_scores, width, label='F1-Score', alpha=0.8)
        
        axes[0, 1].set_title('Precision, Recall, F1-Score Comparison', fontweight='bold')
        axes[0, 1].set_ylabel('Score')
        axes[0, 1].set_xticks(x)
        axes[0, 1].set_xticklabels(models)
        axes[0, 1].legend()
        axes[0, 1].set_ylim(0, 1)
        
        # Plot 3: Confusion Matrix for Best Model
        best_model = max(self.results.keys(), 
                        key=lambda x: self.results[x]['accuracy'])
        cm = np.array(self.results[best_model]['confusion_matrix'])
        
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                   xticklabels=self.class_labels, yticklabels=self.class_labels,
                   ax=axes[1, 0])
        axes[1, 0].set_title(f'Confusion Matrix - {best_model.upper()}', fontweight='bold')
        axes[1, 0].set_xlabel('Predicted')
        axes[1, 0].set_ylabel('Actual')
        
        # Plot 4: Average Confidence Scores
        confidences = [self.results[m]['avg_confidence'] for m in models]
        bars4 = axes[1, 1].bar(models, confidences, color='lightgreen', alpha=0.8)
        axes[1, 1].set_title('Average Prediction Confidence', fontweight='bold')
        axes[1, 1].set_ylabel('Confidence')
        axes[1, 1].set_ylim(0, 1)
        
        # Add value labels
        for bar, conf in zip(bars4, confidences):
            axes[1, 1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                           f'{conf:.3f}', ha='center', va='bottom', fontweight='bold')
        
        plt.tight_layout()
        plt.savefig('evaluation_results/model_comparison_charts.png', 
                   dpi=300, bbox_inches='tight')
        plt.show()
        
        print("📊 Performance charts saved to 'evaluation_results/model_comparison_charts.png'")
    
    def save_results(self):
        """
        Save evaluation results to JSON file
        """
        # Create results directory
        os.makedirs('evaluation_results', exist_ok=True)
        
        # Prepare results for JSON serialization
        json_results = {}
        for model_name, result in self.results.items():
            json_results[model_name] = {
                'accuracy': result['accuracy'],
                'precision': result['precision'],
                'recall': result['recall'],
                'f1_score': result['f1_score'],
                'avg_confidence': result['avg_confidence'],
                'confusion_matrix': result['confusion_matrix']
            }
        
        # Save to JSON
        with open('evaluation_results/performance_metrics.json', 'w') as f:
            json.dump(json_results, f, indent=2)
        
        print("💾 Results saved to 'evaluation_results/performance_metrics.json'")
        
        # Create summary report
        summary = {
            'evaluation_date': pd.Timestamp.now().isoformat(),
            'total_models_evaluated': len(self.results),
            'best_model': max(self.results.keys(), 
                            key=lambda x: self.results[x]['accuracy']),
            'best_accuracy': max(result['accuracy'] for result in self.results.values()),
            'model_rankings': sorted(
                [(name, result['accuracy']) for name, result in self.results.items()],
                key=lambda x: x[1], reverse=True
            )
        }
        
        with open('evaluation_results/evaluation_summary.json', 'w') as f:
            json.dump(summary, f, indent=2)
        
        print("📋 Summary saved to 'evaluation_results/evaluation_summary.json'")

def main():
    """
    Main evaluation function
    """
    print("🩸 Blood Group Detection - Model Evaluation")
    print("=" * 50)
    
    # Initialize evaluator
    # Update these paths according to your setup
    test_data_dir = "../data/test_images"  # Should contain subdirs for each blood group
    models_dir = "../models/"
    
    evaluator = ModelEvaluator(test_data_dir, models_dir)
    
    # Run evaluation
    results = evaluator.evaluate_all_models()
    
    if results:
        print("\n✅ Evaluation completed successfully!")
        print("📊 Check 'evaluation_results/' folder for detailed reports and charts")
    else:
        print("\n❌ Evaluation failed. Please check your test data and model paths.")

if __name__ == "__main__":
    main()