# Acceptance Scenarios (BDD)

## Feature: Role-based registration and dashboard access
Scenario: Register as organizer and get organizer dashboard
  Given I open the registration page
  When I choose role "Organizer" and submit valid details
  Then my account is created
  And I am redirected to the organizer dashboard

Scenario: Register as regular user and get traveler dashboard
  Given I open the registration page
  When I choose role "Regular User" and submit valid details
  Then my account is created
  And I am redirected to the traveler dashboard

## Feature: RSVP and notifications
Scenario: User updates RSVP
  Given I am logged in as a regular user
  And I open a trip detail page
  When I submit RSVP as "Accepted"
  Then RSVP status is saved
  And the organizer receives a notification

## Feature: Trip cancellation
Scenario: Organizer cancels trip
  Given I am logged in as organizer
  And a trip has invited participants
  When I cancel the trip
  Then trip status becomes cancelled
  And invited users receive cancellation notifications

## Feature: Admin analytics
Scenario: Superuser accesses analytics
  Given I am logged in as admin
  When I open analytics page
  Then I see platform KPIs and charts

Scenario: Non-admin blocked from analytics
  Given I am logged in as regular user
  When I open analytics page
  Then I receive forbidden response
