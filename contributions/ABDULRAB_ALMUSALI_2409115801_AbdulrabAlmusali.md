# Contribution Report — Abdulrab Almusali

**Student Name:** ABDULRAB ALMUSALI  
**Student ID:** 2409115801  
**GitHub Username:** AbdulrabAlmusali  
**Project:** CipherPass  
**Component:** Sidebar and Category Navigation

## 1. Sidebar Component Development — `sidebar.py`

My primary contribution to CipherPass was developing the Sidebar component, which serves as the main navigation interface of the application.

I implemented the Sidebar using NiceGUI and Python, organizing the navigation structure and creating the interactive elements required for category selection.

The implementation included:

- Creating the Sidebar using `ui.left_drawer()`.
- Setting up the CipherPass branding and application logo using `ui.icon()`.
- Adding the application title and navigation section.
- Creating the category navigation buttons.
- Assigning icons to category entries.
- Organizing the interface using NiceGUI layout components such as `ui.row()` and `ui.column()`.
- Applying a consistent dark interface with purple accent colors.

## 2. Category Management and Dynamic Rendering

I developed the category navigation to support both predefined sample categories and dynamically supplied category lists.

The main function was:

`create_sidebar(on_category_selected, categories=None)`

Its implementation included:

- Supporting an optional `categories` parameter.
- Using predefined sample categories when no external list is provided.
- Accepting category names supplied by another part of the application.
- Removing duplicate category names using `dict.fromkeys()` while preserving their original order.
- Ensuring that "All Items" appears first in the category list.
- Generating navigation buttons dynamically based on the supplied categories.

This approach avoids depending on a fixed category list and allows the Sidebar to adapt to different category data.

## 3. Category Selection and State Management

I implemented the logic responsible for tracking and updating the selected category.

The implementation included:

**Selected Category State**
- Used a dictionary to maintain the currently selected category.
- Initialized the selection to "All Items".
- Updated the selected category whenever the user clicked a navigation button.

**Category Button References**
- Used a dictionary named `category_buttons` to store references to the generated category buttons.
- Used these references to update the appearance of individual buttons.

**Selection Update Function — `update_selection()`**
- Iterated through the category buttons.
- Compared each category name with the currently selected category.
- Applied the active styling to the selected category.
- Removed the active styling from previously selected categories.

**Category Selection Function — `select_category(name)`**
- Updated the selected category state.
- Called `update_selection()` to refresh the selection styling.
- Called the external `on_category_selected(name)` callback.
- Passed the selected category name to the main application.

This allowed the Sidebar to communicate the user's category selection to other application components without implementing their internal logic.

## 4. Responsive Design and Mobile Navigation

I implemented responsive behavior to make the Sidebar usable on both desktop and mobile screens.

The functionality included:

- Creating a navigation drawer with a defined width.
- Adding a dedicated menu button for mobile navigation.
- Using `drawer.toggle` to open and close the Sidebar.
- Detecting the browser viewport width through `ui.run_javascript()`.
- Checking whether the screen width is below 1024 pixels.
- Automatically hiding the Sidebar after a category is selected on mobile devices.
- Keeping the navigation accessible through the menu button after the drawer is closed.

The category selection function was implemented asynchronously to support the viewport-width check before closing the drawer.

## 5. User Interface Styling and Interaction

I worked on the visual presentation and interaction behavior of the Sidebar to maintain a consistent CipherPass design.

My implementation included:

- Dark background styling.
- Purple accent colors for selected navigation elements.
- Rounded category buttons.
- Hover effects for navigation elements.
- Consistent spacing and alignment.
- Different icons for the main navigation entry and individual categories.
- Clear visual distinction between selected and unselected categories.
- A mobile-friendly navigation button.

The design direction was based on a professional dashboard layout while maintaining the CipherPass application identity.

## 6. Independent Testing — `test_sidebar.py`

I created a separate testing file to run the Sidebar independently from the main application.

The testing implementation included:

- Importing the Sidebar component.
- Initializing a standalone NiceGUI application.
- Supplying sample category data.
- Creating a callback function to receive the selected category name.
- Displaying a notification using `ui.notify()` when a category was selected.
- Running the test application locally through `ui.run()`.
- Using a separate local port (`8090`) for the testing application.

I manually tested the following behaviors:

- Displaying the Sidebar and its categories.
- Selecting different categories.
- Updating the active category styling.
- Passing the selected category name to the callback.
- Displaying categories supplied through the dynamic category parameter.
- Testing the mobile navigation behavior.
- Closing the Sidebar after selecting a category on mobile.
- Reopening the Sidebar using the mobile menu button.

I also used Chrome DevTools device emulation, including the iPhone 16 Pro Max viewport, to examine the responsive behavior.

## 7. Scope of My Contribution

My assigned responsibility was the Sidebar and category navigation component.

My work focused on:

- Initial Sidebar implementation.
- Category navigation interface.
- Dynamic category support.
- Category selection and active-state management.
- Callback communication with the main application.
- Responsive desktop and mobile behavior.
- User interface styling.
- Independent testing of the Sidebar.

The subsequent database integration and expanded application-level Sidebar functionality were part of the team's later development and integration work. I do not claim authorship of those later additions.

I was not responsible for the database, encryption, password cards, search functionality, password details panels, vault management, or other components assigned to different team members.

## 8. Summary of Technical Contributions

My main technical contribution to CipherPass was developing the initial Sidebar navigation component and its supporting interaction logic.

I implemented dynamic category rendering, category selection state management, active button styling, callback communication, and responsive mobile navigation.

I also created an independent testing application to verify the component's functionality before integration with the main project.

The component provided the initial navigation structure for CipherPass and established a reusable foundation for connecting category navigation with the rest of the application.