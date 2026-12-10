
cd yourID_csc8204 // go to the directory of your submission

git init // Init git as soon as you started working on the submission 

# Work on coursework
git add .
git commit -m "Initial submission"

# Continue working and commit your changes regularly.  
git add path_to_file // if you add a new file to the template that you will submit later, make sure to add it to the repository 

git commit -m "Progress I: Improve the misuse case diagram"

# Create a git bundle to submit as your coursework 
git bundle create yourID.bundle --all // replace yourID with your student id 


