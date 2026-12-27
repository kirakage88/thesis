"""Lines of the explainer clips: writes the .srt files and the voice-over MP3s.

    python narration.py                              en-GB-RyanNeural
    python narration.py sampling gmm_data       only the clips named
    python narration.py --voice en-GB-SoniaNeural
    python narration.py --srt-only                   no internet needed
"""
import argparse
import asyncio
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[1] / "animations"  # the finished clips live at the repository root
SLOT = 5  # seconds per line
VOICE = "en-GB-RyanNeural"
HOOK = "This aircon looks fine. But is it behaving normally?"
DOT = "Every 10 seconds of readings becomes one dot."
HEALTHY = "The model only ever learns from healthy units."
CHECK = "Unusual enough to cross the line? Check that unit."
ODD = "One person here is not like the others."
CLIPS = {
    "isolation_forest_data": [
        HOOK,
        DOT,
        HEALTHY,
        'It keeps slicing the dots apart at random.',
        'A dot that gets alone quickly is unusual.',
        'So how does it really work inside?',
        'The slicing is stored as a tree.',
        'Every cut is one yes-or-no branch.',
        'Each tree sees only a random sample of windows.',
        'With 256 windows, a tree stops after 8 levels.',
        'A short path means a dot was easy to isolate.',
        'Many trees are asked, and their paths are averaged.',
        'The average becomes a score from 0 to 1.',
        'Near 1 is very unusual. Near a half is not.',
        'Parameters are what the model builds from data.',
        'Here: which number each cut uses, and where.',
        'These are drawn at random, not optimised.',
        'Hyperparameters are what we set before training.',
        'More trees: a steadier score, but slower.',
        'Samples: how many windows each tree sees.',
        'We try three sample sizes.',
        'With 100 or 200 trees, that makes 6 settings.',
        'It does this with all 20 numbers, not just two.',
        CHECK,
    ],
    "isolation_forest_analogy": [
        ODD,
        "Think of each classmate as one dot.",
        "Ask random yes-or-no questions.",
        "After each one, the group gets smaller.",
        "The unusual one ends up alone first.",
        "Our aircon readings are sorted the same way.",
    ],
    "one_class_svm_data": [
        HOOK,
        DOT,
        HEALTHY,
        'It draws a boundary around the healthy dots.',
        'A dot far outside that boundary is unusual.',
        'So how is that boundary made?',
        'Each dot spreads a little influence around it.',
        'A kernel measures how alike two dots are.',
        'Close gives nearly 1. Far gives nearly 0.',
        'The model adds up likeness to a few key dots.',
        'Those key dots are called support vectors.',
        'Enough likeness means inside.',
        'Our score is how far a dot falls outside.',
        'Parameters are learned from the healthy data.',
        'Here: the support vectors, weights, and an offset.',
        'Hyperparameters are what we set before training.',
        'Nu caps the share of training dots left outside.',
        'A bigger nu draws a tighter boundary.',
        "Gamma sets how far each dot's influence reaches.",
        'High gamma: a wiggly boundary that can overfit.',
        'Low gamma: a smooth, loose boundary.',
        'We try 3 values of each, so 9 settings.',
        'It does this with all 20 numbers, not just two.',
        CHECK,
    ],
    "one_class_svm_analogy": [
        ODD,
        "Picture where each one stands in the yard.",
        "Stretch a rope around where most of them are.",
        "It bends to fit the crowd, leaving a few outside.",
        "Far outside the rope? That one is unusual.",
        "Our aircon readings are roped in the same way.",
    ],
    "gmm_data": [
        HOOK,
        DOT,
        HEALTHY,
        'It describes the healthy dots as soft clouds.',
        'A dot where the clouds are thin is unusual.',
        'So how are those clouds placed?',
        'Each cloud is a Gaussian, a bell seen from above.',
        'We start with rough guesses.',
        'Step one: each dot is shared among the clouds.',
        'Step two: each cloud moves and reshapes to match.',
        'Repeat until the fit stops improving.',
        'This is called expectation-maximisation, or EM.',
        'The score: how unlikely the clouds find a dot.',
        'Parameters are learned from the healthy data.',
        "Each cloud's centre, shape, and share of the dots.",
        'Hyperparameters are what we set before training.',
        'Too few clouds blur different patterns together.',
        'Too many start chasing single dots.',
        'Diagonal clouds cannot tilt.',
        'Full clouds tilt, following linked readings.',
        'The basic run picks 1 to 5 by a score called BIC.',
        'Tuning tries 1 to 5 clouds in both shapes.',
        'It does this with all 20 numbers, not just two.',
        CHECK,
    ],
    "gmm_analogy": [
        ODD,
        "Picture where each one sits in the canteen.",
        "Friends sit in a few usual groups.",
        "We note where each group usually is.",
        "Someone far from every group is unusual.",
        "Our aircon readings are grouped the same way.",
    ],
    "autoencoder_data": [
        HOOK,
        'Every 10 seconds of readings becomes 20 numbers.',
        HEALTHY,
        'It squeezes them down, then rebuilds them.',
        'A bad rebuild means the reading is unusual.',
        'So what is inside?',
        'A small neural network, built in layers.',
        '20 numbers go to 12, 6, 12, then 20.',
        'Each unit adds up its inputs, each with a weight.',
        'The narrow middle cannot copy everything.',
        'So it must learn how healthy readings move together.',
        'Training compares the output with the input.',
        'Then every weight is nudged to shrink the error.',
        'It goes through the training data 200 times.',
        'The score is the average squared rebuild error.',
        'Parameters are the weights and biases it learns.',
        'Our network has 674 of them.',
        'Hyperparameters are set by us, not learned.',
        'Middle size: we try 3, 6, or 10 numbers.',
        'Too wide, and it may copy odd readings too.',
        'Weight decay keeps the weights small.',
        'Fixed for now: 200 passes and the step size.',
        'Three sizes and two decays make 6 settings.',
        CHECK,
    ],
    "autoencoder_analogy": [
        "Can an artist redraw someone from a few notes?",
        "The artist practises only on the usual classmates.",
        "Each face is squeezed into a few short notes.",
        "Then it is drawn again from those notes alone.",
        "The unusual one comes out wrong.",
        "Our aircon readings are redrawn the same way.",
    ],
    "readings_to_numbers": [
        "How do raw sensor readings become numbers?",
        "We record one trial of 60 seconds.",
        "We cut it into six windows of 10 seconds.",
        "Each window is summarised, sensor group by group.",
        "That gives 20 numbers for every window.",
        "Each window is scored. The trial takes the middle.",
    ],
    "cross_validation": [
        'First, what is k-fold cross-validation?',
        'Cut the data into k equal parts, called folds.',
        'Train on all but one, and test on that one.',
        'Repeat until every fold has had a turn as the test.',
        'In our study k is 20, and each fold is one whole unit.',
        'Train on 19 aircons, then score the one left out.',
        'After 20 turns, every unit was scored as a stranger.',
        'The alarm line is the 95th percentile of those scores.',
        'But each unit helped to place that line.',
        'So to count false alarms, set one unit aside first.',
        'Build its line from the other 19, the same way.',
        'Then a model of those 19 scores the unit set aside.',
        'Do this for all 20. The share flagged is the FPR.',
        'Our pass rule allows 15% at most.',
        'Last, the gap, which helps choose the model settings.',
        'Here the 20 units form 5 folds of 4 units.',
        'Train on 16 units, and set the line from them.',
        'Count false alarms on those 16, and on the other 4.',
        'The gap is held-out alarms minus training alarms.',
        'A big gap means the model memorised its units.',
        'We allow 5 points, averaged over the 5 folds.',
    ],
    "h1": [
        "First question: do the sensors react to a fault?",
        "Three faults: blocked air, slow fan, loose panel.",
        "We record before, with, and after each fault.",
        "Each sensor group is compared, before against with.",
        "Next question: does adding vibration help?",
        "We run it with and without vibration, then compare.",
    ],
    "h2": [
        "Second question: which model can we trust?",
        "All four learn from healthy units only.",
        "To pass, catch at least 80% of fault trials.",
        "And raise false alarms on 15% of healthy ones at most.",
        "Why both? Think of a 38 degree fever line.",
        "All rise from 36.5 to about 37.3.",
        'The Wilcoxon test passes: the rise is real.',
        'Detection fails: nobody crosses the line.',
        "Then we compress the 20 numbers using PCA.",
        "It passes if it loses less than 0.03 in AUC.",
    ],
    "h3_h4": [
        "Two more questions remain.",
        "Can one comfort index replace four room readings?",
        "It counts only if the AUC clearly goes up.",
        "Do false alarms rise on units never seen before?",
        "A rise of 5 points or less is acceptable.",
        "We also describe how room conditions affect scores.",
    ],
    "term_auc": [
        'What does AUC tell us?',
        'Take one trial with a fault, and one without.',
        'Did the model score the fault one higher?',
        'Now try every possible pair.',
        'AUC is the share of pairs it gets right.',
        'Now draw it. Slide a line from high to low.',
        'Each fault dot it passes: the curve steps up.',
        'Each healthy dot it passes: a step right.',
        'The area under it, the integral, is the AUC.',
        'Each square is one pair. Same 15 of 16.',
        'One means perfect. A half is a coin toss.',
        'It judges the ranking, before any line is drawn.',
    ],
    "term_tpr_fpr": [
        'Think of a smoke alarm.',
        'A real fire that rings it is a catch.',
        'Burnt toast that rings it is a false alarm.',
        'TPR: of all real fires, how many were caught?',
        'FPR: of all harmless cases, how many rang?',
        'For us, fire means fault, and toast means healthy.',
        'We want 80% caught, and 15% false alarms at most.',
    ],
    "term_wilcoxon_holm": [
        'Did the fault really change the readings?',
        'Compare each before with its after, pair by pair.',
        'The usual tool for this is the paired t-test.',
        'But it expects the changes to form a bell shape.',
        'Our scores may lean one way, with wild values.',
        'So we do not assume a bell shape at all.',
        'Wilcoxon is the non-parametric partner. It ranks.',
        'If it were a bell after all, we lose very little.',
        'Rank the changes from smallest to largest.',
        'Add up the ranks that went up, and down.',
        'If nearly all went up, luck is unlikely.',
        'That chance is the p-value. Small is convincing.',
        'But run 15 tests, and one may win by luck.',
        'Holm sets a stricter bar, strongest result first.',
        'At the first one that fails, we stop.',
    ],
    "term_shapiro_wilk": [
        'Are our changes shaped like a bell? We check.',
        'The check is called the Shapiro-Wilk test.',
        'First, sort the changes, smallest to largest.',
        'Then ask where a perfect bell would put each one.',
        'Plot one against the other. A bell gives a line.',
        'W measures the fit. Close to 1 is a good fit.',
        'Leaning data bends the line, and W drops.',
        'p below 0.05: they do not look like a bell.',
        'A higher p is not proof that they are a bell.',
        'With few values, it can easily miss a bend.',
        'In H1 we report it. Wilcoxon is used anyway.',
        'So the test is set in advance, not picked after.',
    ],
    "intro_3d": [
        'This is a split-type aircon, cooling a room.',
        'It seems fine. But problems can start quietly.',
        'Slightly weaker cooling is easy to miss.',
        'So we place sensors on and around the unit.',
        'A model learns what healthy looks like.',
        'If something looks unusual, check the unit.',
    ],
    "term_bootstrap": [
        'How sure are we about one number?',
        'We cannot repeat the whole study many times.',
        'So we redraw from the data we already have.',
        'Like names from a hat, putting each one back.',
        'Some come out twice. Some not at all.',
        'Work out the number again, 2,000 times.',
        'The spread of answers is the uncertainty range.',
        'A narrow range means a steadier result.',
        'Careful: 95% is not the odds for this one range.',
        'The true value is fixed. This range has it or not.',
        'Imagine repeating the whole study: new ranges.',
        'About 95 in 100 of them would hold the true value.',
    ],
    "term_pca": [
        'Twenty numbers are a lot to look at.',
        'Many of them rise and fall together.',
        'PCA finds the direction with the most spread.',
        'Then the next one, at a right angle.',
        'Like choosing the best angle for a shadow.',
        'Each PC is a weighted mix of the numbers.',
        'The weights are loadings. Most spread wins.',
        'Square a loading to get its percentage.',
        'Within one PC, the percentages add to 100.',
        'A big share does not prove it spots faults.',
        'We keep enough to cover 95% of the spread.',
        'Fewer numbers, nearly the same picture.',
        'Think of compressing a photo, a grid of numbers.',
        'It splits into layers, most important first.',
        'Add the layers back, and the picture sharpens.',
        'A few layers already look like the original.',
        'Tiny details go last. So might a small fault.',
    ],
    "term_pmv": [
        'How warm does a room feel to people?',
        'PMV predicts the average vote of a group.',
        'Minus three is cold. Plus three is hot.',
        'Zero means neutral.',
        'It uses air temperature, humidity and air speed.',
        'Also how active you are, and what you wear.',
        'We fix those: seated work, light clothes.',
        'So one number stands for how the room feels.',
    ],
    "term_z_score": [
        'Is 180 centimetres tall?',
        'It depends on who is around you.',
        'First, find the class average.',
        'Then see how much people usually differ.',
        'A z-score counts those steps from the average.',
        'Zero is typical. Three is very unusual.',
        'We measure each reading against healthy units.',
        'So why does machine learning need this?',
        'Our 20 features come in different units and sizes.',
        'A change of 2 hertz looks bigger than a change of 0.8 amps.',
        'But hertz usually wanders by 4, and the current by only 0.4.',
        "So it's half a step against two whole steps.",
        'Without scaling, big numbers can drown out the small ones.',
        'That matters most for the One-Class SVM and the Autoencoder.',
        'The Gaussian Mixture feels it a little, Isolation Forest barely.',
        'We take the average and spread from healthy training data only.',
        'Then we use those same two numbers on every later reading.',
        'Scaling only shifts and stretches. Unusual still means check it.',
    ],
    "term_esp_now": [
        'How do the sensor boards send readings?',
        'Wi-Fi usually goes through a router.',
        'ESP-NOW lets boards talk to each other directly.',
        'Like passing a note straight to a friend.',
        'Three of our boards send to one receiver.',
        'The receiver hands the data to the laptop by USB.',
        'Each packet is numbered, so gaps show up.',
        'The current board uses Wi-Fi instead.',
    ],
    "ai_and_ml": [
        'So, what exactly is AI? And where does machine learning fit in?',
        'AI is any machine doing a task that seems to need some thinking,',
        'like recognising a face, or finding the fastest way home.',
        'Machine learning is one part of AI.',
        'Instead of being told every step, it learns from examples.',
        "And inside that, there's deep learning,",
        'which uses neural networks with many layers.',
        "You'll often hear AI split into two kinds: traditional and generative.",
        'Traditional AI, or predictive AI, sorts, predicts, or scores things.',
        'Picture making a roast chicken. First, the algorithmic way.',
        'You start with ingredients, and a recipe that someone wrote.',
        'Follow the steps one by one, and out comes the roast chicken.',
        "It's easy to trace, but someone has to write every step.",
        'Machine learning, the predictive kind, turns this around.',
        'You give it the ingredients, and lots of finished roast chickens.',
        'From those examples, it works out the recipe for itself.',
        "That's learning with answers. Later, you'll see ours has none.",
        'Either way, nothing new is created. It only judges or predicts.',
        'Generative AI is different, because it creates something new.',
        'It can write text, draw pictures, or even compose music.',
        'To do that, it learns from an enormous number of examples.',
        'The best-known kind is the large language model, or LLM.',
        "You've probably met GPT, which powers ChatGPT, or Google's Gemini.",
        "There's also Claude from Anthropic, and Llama from Meta.",
        'An LLM writes its answer one small piece at a time.',
        'It can sound completely sure of itself, and still be wrong.',
        "So why don't we use an LLM in this study?",
        "First, it's built for language, but our data is sensor numbers.",
        "Second, it doesn't know what's normal for the units we study.",
        'Third, its answers can vary, and we need the same score every time.',
        "And it's big and costly, while our models run on a laptop.",
        "So our models don't create anything. They just score the readings.",
        'Now, how does a machine actually learn?',
        'It looks at examples, and adjusts a model until it fits them.',
        'Then we check it on examples it has never seen before.',
        'There are three main ways to learn.',
        'The first is supervised learning, where every example has an answer.',
        'Think of photos already marked as cat or dog.',
        'The model then picks a label, or predicts a number.',
        'The second is unsupervised learning, where no answers are given.',
        'The model has to find the patterns on its own,',
        "by grouping similar things, or spotting the ones that don't fit.",
        'The third is reinforcement learning, which is learning by trying.',
        'Every action earns either a reward or a penalty,',
        'a bit like training a dog with treats.',
        'Some methods mix these, like semi-supervised learning.',
        'So, which one is our study?',
        'Our models learn only from healthy aircon readings.',
        'While learning, they never see a single fault label.',
        "That's why we call it unsupervised anomaly detection.",
        'We compare four models: Isolation Forest, One-Class SVM,',
        'a Gaussian Mixture Model, and an Autoencoder.',
        "And remember: unusual means go check it, not that it's broken.",
    ],
    "sampling": [
        'How do we collect the data?',
        'One trial is 60 seconds of readings.',
        'It is cut into six windows of 10 seconds.',
        'Healthy units: 20 split-type aircons on campus.',
        'One visit to a unit records 20 trials.',
        'One round is one visit to each of the 20 units.',
        'The visit order is shuffled at random.',
        'We aim for 3 rounds, and at least 2.',
        'Two rounds make 800 trials.',
        'Injected units: 3 home aircons, kept separate.',
        'Three faults: blocked air, slow fan, loose panel.',
        'Each is recorded before, during, and after.',
        'That is 20 trials at each stage.',
        'So 180 trials per unit, and 540 in all.',
        'The same setup each time: cooling at 20 degrees.',
        'Only healthy units teach the models.',
        'Injected units are used only to test them.',
        'Trials from one visit are alike, not independent.',
    ],
    "hyperparameter_tuning": [
        'What is hyperparameter tuning?',
        'Parameters are what a model learns from data.',
        'Hyperparameters are what we set before it learns.',
        'Like oven heat: set it first, then bake.',
        'Overfit: new healthy units look unusual.',
        'Underfit: the healthy pattern is missed.',
        'Grid search tries every combination on a list.',
        'Isolation Forest has 6 to try.',
        'One-Class SVM has 9.',
        'The Gaussian Mixture has 10.',
        'The Autoencoder has 6.',
        '31 settings in all. How do we judge one?',
        'Split the healthy units into five groups.',
        'Train on four groups, and hold one out.',
        'Set the alarm line from the training scores.',
        'Count false alarms on both sides.',
        'The gap is held-out minus training.',
        'Repeat until every group has been held out.',
        'We keep settings with a gap of 5 points or less.',
        'If none passes, we take the smallest gap.',
        'Autoencoder: the smallest rebuild error wins.',
        'GMM: the best fit on held-out units wins.',
        'The other two: false alarms nearest to 5%.',
        'A near tie goes to the simpler setting.',
        'Still open: tune once, or again inside every test.',
        'No fault data is used for tuning.',
    ],
}


def stamp(seconds):
    whole, ms = divmod(round(seconds * 1000), 1000)
    return f"00:{whole // 60:02d}:{whole % 60:02d},{ms:03d}"


# numbered in viewing order
FOLDERS = {
    'intro_3d': '00 Intro',
    'ai_and_ml': '01 AI and Machine Learning',
    'esp_now': '02 ESP-NOW',
    'sampling': '03 Sampling',
    'readings_to_numbers': '04 Readings to Numbers',
    'z_score': '05 Z-Score',
    'isolation_forest': '06 Isolation Forest',
    'one_class_svm': '07 One-Class SVM',
    'gmm': '08 GMM',
    'autoencoder': '09 Autoencoder',
    'hyperparameter_tuning': '10 Hyperparameter Tuning',
    'tpr_fpr': '11 TPR and FPR',
    'auc': '12 AUC',
    'cross_validation': '13 20-Fold Unit Cross-Validation',
    'shapiro_wilk': '14 Shapiro-Wilk',
    'wilcoxon_holm': '15 Wilcoxon and Holm',
    'bootstrap': '16 Bootstrap',
    'h1': '17 H1',
    'pca': '18 PCA',
    'h2': '19 H2',
    'pmv': '20 PMV',
    'h3_h4': '21 H3 and H4',
}
MODELS = ("isolation_forest", "one_class_svm", "gmm", "autoencoder")
PARTS = HERE / "media" / "parts"  # a model's analogy and data renders, joined into one video by render.py


def output_dir(clip):
    """animations/<NN title>/; a model's two halves are rendered into PARTS first."""
    if clip.endswith(("_data", "_analogy")):
        folder = PARTS
    else:
        folder = OUTPUT / FOLDERS[clip.removeprefix("term_")]
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def timing_path(clip, voice=VOICE):
    """Line start times of a paced clip, saved by its render."""
    return HERE / "audio" / voice / clip / "timing.json"


def write_srt(clip):
    path = timing_path(clip)
    lines = CLIPS[clip + "_analogy"] + CLIPS[clip + "_data"] if clip in MODELS else CLIPS[clip]
    starts = json.loads(path.read_text()) if path.exists() else [i * SLOT for i in range(len(lines) + 1)]
    blocks = [f"{i + 1}\n{stamp(starts[i])} --> {stamp(starts[i + 1])}\n{text}\n"
              for i, text in enumerate(lines)]
    (output_dir(clip) / f"{clip}.srt").write_text("\n".join(blocks), encoding="utf-8")


def audio_path(clip, number, voice=VOICE):
    return HERE / "audio" / voice / clip / f"line{number}.mp3"


async def speak(clip, voice):
    import edge_tts
    for i, text in enumerate(CLIPS[clip], 1):
        path = audio_path(clip, i, voice)
        path.parent.mkdir(parents=True, exist_ok=True)
        await edge_tts.Communicate(text, voice).save(str(path))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="*", help="default: all")
    ap.add_argument("--voice", default=VOICE)
    ap.add_argument("--srt-only", action="store_true")
    args = ap.parse_args()
    for clip in args.clips or CLIPS:
        write_srt(clip)
        if not args.srt_only:
            asyncio.run(speak(clip, args.voice))


if __name__ == "__main__":
    main()
