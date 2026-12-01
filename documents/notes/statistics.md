## xxxxHypothesis 1A - Pre v Post

- Only the faulty set will be used.
- When using standardizing, the mean and stdev of the healthy will be used.
- Trial scores are arranged by pairs so: (Pre - Post)
- Wilcoxon Signed Rank Test will be used.
- There will be 10 paired differences in one test.
- Every sensor in the 5 sensor groups will be tested which will have 5 tests.
- Every fault will be tested also so 3 x 5 will be 15 Wilcoxon Signed Rank Test per unit.
- Holm correction is used because there are multiple tests.

## Hypothesis 1B base vs base + vibration

- Base is ambient + thermal + current. The second case is base + vibration

- These are the steps to obtain the trial scores uses for the test:
  
  1. For the base: for each feature get the mean and the standard deviation of the healthy unit dataset.
  2. Standardize the feature using the mean and the stdev in both the healthy and faulty dataset.
  3. Obtain the base window scores by averaging all feature groups except vibration and airflow.
  4. Get the trial score by getting the median of these 6 window scores. Do the same for the healthy dataset as well.
  5. Get the standard deviation of the trial scores of the healthy dataset then divide each of the trial scores in the fault dataset with the standard deviation.
  6. For the vibration: repeat steps 1 to 6 while also including vibration.

- There will be a total of 3 Wilcoxon tests base on fault type. A Holm Correction will also be used.  

## Hypothesis 2A Model Comparison

- 2 units x 3 Faults x 2 Phases x 10 Trials x 6 Windows where 1 pair = 2 Phases x 1 Trial.

- There are a total of 60 pairs across 2 units and 3 phases.

- ### Steps associated in this Hypothesis.
1. #### Windows
   
   - 4 model scores
   
   - pre and post
   
   - 3 Faults
   
   - 4 Model x 3 faults = 12 Wilcoxon Tests
     
     

Sample Table for Unit 1: Fault A

| Phase | Window | IF  | AE  | GMM | SVM |
| ----- | ------ | --- | --- | --- |:--- |
| pre   | 1      | x   | x   | x   | x   |
|       | 2      | x   | x   | x   | x   |
|       | 3      | x   | x   | x   | x   |
|       | 4      | x   | x   | x   | x   |
|       | 5      | x   | x   | x   | x   |
|       | 6      | x   | x   | x   | x   |
| post  | 1      | x   | x   | x   | x   |
|       | 2      | x   | x   | x   | x   |
|       | 3      | x   | x   | x   | x   |
|       | 4      | x   | x   | x   | x   |
|       | 5      | x   | x   | x   | x   |
|       | 6      | x   | x   | x   | x   |

Since there are 10 pairs, a window table for one unit per fault will have 120 rows.



2. #### Trial Scores
   
   - 4 Model Scores
   
   - pre and post
   
   - 3 Faults

$S_{trial} = \text{median} (S_{windows})$

The score of one trial is the median of the six windows.

Sample Table for One Unit

| Fault A | IF  | AE  | GMM | SVM |
| ------- | --- | --- | --- | --- |
| pre     | s   | s   | s   | s   |
| post    | s   | s   | s   | s   |

| Fault B | IF  | AE  | GMM | SVM |
| ------- | --- | --- | --- | --- |
| pre     | s   | s   | s   | s   |
| post    | s   | s   | s   | s   |

| Fault C | IF  | AE  | GMM | SVM |
| ------- | --- | --- | --- | --- |
| pre     | s   | s   | s   | s   |
| post    | s   | s   | s   | s   |



3. #### Wilcoxon Signed Rank Test
- One Test will have 20 pairs. There will be 12 model x fault tests.

- Each model will be tested pre and post per fault test.

- Holm Correction will also be applied.
4. #### Threshold
   
   A threshold is the trial score used to separate what is the predicted healthy and faulty unit.
   The threshold uses the healthy scores from the healthy unit dataset just like the mean and the standard deviation. 
   $\tau_\alpha = Q_{1-\alpha}(\text {Healthy Scores})$
   
   - Where $\alpha \in \left(0.05, 0.15\right)$
   
   - Anything above $\tau_\alpha$ is predicted as faulty.

5. #### Confusion Matrix
   
   A confusion matrix is used to compare predicted labels against actual outcomes .
   A Sample Confusion Matrix
   
   |          | Predicted Faulty | Predicted Healthy |
   | -------- | ---------------- | ----------------- |
   | **Post** | *TP*             | *FN*              |
   | **Pre**  | *FP*             | *TN*              |
   
   - **TP** - True Positive.
   
   - **FN** - False Negative
   
   - **FP** - False Positive
   
   - **TN** - True Negative
   
   - **True Positive Rate** - the probability of actual positives that are correctly identified. Also known as *sensitivity*.
   
   - **False Positive rate** - the probability of actual negative cases that are mistakenly predicted ad positive.
   
   $TPR = \frac{TP}{TP+FN}$
   $FPR=\frac{FP}{FP+TN}$
   Both TPR and FPR are essential for the ROC Curve and the AUC as well. 

6. #### TPR and FPR
   
   - This is a sample table for one model for two units and 3 faults before putting inside a threshold.
   
   | Model A | Scores        |
   | ------- | ------------- |
   | *pre*   | $N_{pre}=60$  |
   | *post*  | $N_{post}=60$ |
   
   $TP=N(Scores_{post} \ge \tau_\alpha)$
   $FN=N(Scores_{post} < \tau_\alpha)$
   $TN=N(Scores_{pre} < \tau_\alpha)$
   $FP=N(Scores_{pre} \ge \tau_\alpha)$
   
   - TPR and FPR can be in terms of probability.
   
   $TPR=P(Scores_{post}\ge\tau_\alpha)$
   $FPR=P(Scores_{pre}\ge\tau_\alpha)$
   
   

7. ### AUC

**AUC** stands for *Area Under the Curve* and most commonly refers to the **Area under the Receiver Operating Characteristic Curve**, a metric from 0 to 1 that measures how well a classification model separates positive and negative classes across all thresholds. 

**AUC** can be calculated using a geometric integral over the ROC curve or a pairwise comparison formula. 



- Integral Formula

$AUC = \int_{0}^{1} TPR(FPR) \,d(FPR)$



- Mann-Whitney U Statistic (A simpler approach)

$AUC=\frac{U}{N_{pre}\times N_{post}}$

where $U = \sum_{i=1}^{n^{pre}} \sum_{j=1}^{n^{post}} S\big(S^{post}_i,\, S^{pre}_j\big), \qquad S\big(S^{post}_i, S^{pre}_j\big) = \begin{cases} 1 & S^{post}_i > S^{pre}_j \\ 0.5 & S^{post}_i = S^{pre}_j \\ 0 & S^{post}_i < S^{pre}_j \end{cases}$

There are 10x10 = 100 pairs combination. One pre and post are randomly chose and paired. 

An AUC of 1.0 means perfect separation, 0.5 means random guessing. Higher values indicate class separation.

Comparing two models by AUC works best when classes are roughly balanced while PR-AUC works best when classes are imbalanced. 



6. ### Bootstrapping

Recompute with replacements.

    1. Draw 60 random pre and post with replacement.

    2. Recompute AUC.

    3. Repeate B = 2000 times.

    4. Read B

    5. Turn B into interval.

$95\%\,=[Q_{2.5\%}AUC^*,\,Q_{95\%}AUC^*]$



7. #### Comparison using Bootstrapping

$\Delta AUC^* = AUC^*_A-AUC^*_B$

If $0 \notin [Q_{2.5\%}\Delta AUC^*,\,Q_{95\%}\Delta AUC^*]$ then A is better than B if positive or B is better if negative.

If $0 \in [Q_{2.5\%}\Delta AUC^*,\,Q_{95\%}\Delta AUC^*]$ then A and B are roughly the same. 
