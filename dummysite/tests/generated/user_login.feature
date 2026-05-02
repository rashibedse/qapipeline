Feature: User Login

Scenario: Successful login with valid credentials
  Given I am on the TechMart login page
  When I enter a valid email
  And I enter a valid password
  And I click login
  Then I should be logged in

Scenario: Incorrect email and successful password login
  Given I am on the TechMart login page
  When I enter an incorrect email
  And I enter a valid password
  And I click login
  Then I should see error message for email

Scenario: Correct email and incorrect password login
  Given I am on the TechMart login page
  When I enter a valid email
  And I enter an incorrect password
  And I click login
  Then I should see error message for password

Scenario: Incorrect email and incorrect password login
  Given I am on the TechMart login page
  When I enter an incorrect email
  And I enter an incorrect password
  And I click login
  Then I should see error message for email
  And I should see error message for password