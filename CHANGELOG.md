# Changelog

## Unreleased

### Features

- price-level field in the demo, short README for recruiters, updated decks and site
- record the price level of the snapshot and report level-adjusted temporal scores
- data validation, checksummed model files and a hardened CI
- check the model against another snapshot (frozen and forward in time)
- leave-one-neighbourhood-out check, and fix text encoding on Windows
- end-to-end CI smoke test, run record and range uncertainty
- show the filter funnel as bars with the number removed and why
- place each Q&A item in the site section where it applies
- add a clarifying Q&A item to the drivers section
- add two clarifying Q&A items to the method section
- add two clarifying Q&A items to the data section
- add one clarifying Q&A item to the problem section
- add two short Q&A items after the at-a-glance box
- add a decisions slide and a decisions section before the method
- add the Q&A section and an at-a-glance summary to the site
- one-page site, merged presentation and Q&A notes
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

- harden the FastAPI example and its Docker image
- accept the blank values found in a fresh September 2026 download
- split the Pages workflow into build and deploy jobs
- say clearly that the data links go to Inside Airbnb
- wrap a long line in the site build script
- group the questions after the text of each site section
- style the site questions as consistent cards with even spacing
- show the demo link once and use neutral wording on the site
- bind the loop variable in the site build so the lint passes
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

- point the demo links at the reconnected Streamlit app
- record that the Docker image was built and run
- add deployment guides and a FastAPI example with Docker and monitoring
- refresh site downloads after the model guide links
- add guide for reusing the model
- add Pages badge to README
- add language switcher to README
- add community health files and GitHub templates
- refresh the changelog
- rebalance the decks to about 70% business and 30% technical
- add a business-value slide and an ROI line to the decks
- report the level-adjusted temporal results
- update the data note now that the validation thresholds are fixed
- record the more-data and price-level experiments
- say 'strongest signals' on slide 6 instead of what moves the price
- correct overstated claims, add the ML Test Score review and a stricter site
- add the data used (files, links, filter funnel) and correct two Q&A figures
- rewrite the READMEs in a standard research-project layout with site and demo links
- point links to the renamed repository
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
- rename files to kebab-case and add gitignore

### Continuous integration

- harden PR automation
- add PR labelling, assignment and label sync automation
- add a privacy check for machine paths and private folders
- add github actions workflow and mit licence

### Chores

- keep Dependabot off the model's pinned versions
- bump actions/setup-python from 5.6.0 to 7.1.0
- bump actions/configure-pages from 5.0.0 to 6.0.0
- bump actions/deploy-pages from 4.0.5 to 5.0.1
- bump actions/checkout from 4.4.0 to 7.0.1
- bump actions/upload-pages-artifact from 3.0.1 to 5.0.0
- ignore the course brief, personal tool settings and office lock files
- add a clean tech stack document
- ignore more local, secret and editor files
- add makefile and changelog generator
- pin dependency versions
- ignore python cache
- scaffold repository structure
- ignore virtual environment
- ignore data folder
