# Changelog

## Unreleased

### Features

- add test results by group to the evaluation
- credit Inside Airbnb in the app sidebar
- add data sources notebook and review aggregates
- add english, spanish and german language selector to the app
- add streamlit demo for central madrid price suggestions
- save app metadata after training
- retrain models with simplified features
- add test set results
- add training and evaluation notebook
- add trained models and cross-validation results
- add training and evaluation pipeline
- add cleaning and exploratory analysis notebook
- add metro, landmark and listing density features
- add neighbourhood location score from guest ratings
- restrict training data to central well-rated listings
- keep only active listings for training
- add data processing for small madrid apartments

### Fixes

- keep the changelog generator idempotent
- clamp the price range and read app figures from the models
- build app metadata from the training split and honour custom paths

### Refactoring

- satisfy the linters
- reuse review aggregates in the eda notebook
- use neighbourhood-level location features

### Tests

- add automated tests with synthetic data

### Documentation

- add independence notice, third-party credits and a note on the knn model file
- remove a local path from the notebook output
- link the model card and drop numbers that drift
- add the model card with tests for its example and numbers
- correct the test count in the readmes
- link citation, data notice and make targets in the readmes
- add citation file, data notice and documents licence
- use the full name in the licence
- document testing, ci and licence
- state that photos need permission in next steps
- add data license and attribution to readmes and reports
- add research direction to the business report
- add business report in english, spanish and german
- update readmes and tech stack for decks and final choices
- add business and technical decks in english, spanish and german
- add readme with results in english, spanish and german
- state central madrid scope in the project question
- use english names and fix folder spelling
- rename files to kebab-case and add gitignore

### Continuous integration

- add a privacy check for machine paths and private folders
- add github actions workflow and mit licence

### Chores

- add a clean tech stack document
- ignore more local, secret and editor files
- add makefile and changelog generator
- pin dependency versions
- ignore python cache
- scaffold repository structure
- ignore virtual environment
- ignore data folder
