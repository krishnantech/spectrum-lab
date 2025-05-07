# Behavior Data Collector

The vision of this project is to create an extensible database layer to capture behaviors and count of their correct or incorrect outcomes, followed by multiple user interface options to integrate with this layer, starting out with mobile apps followed by voice assistant integrations.

## Components
Components and their interactions are at [Components.docx](./Components.docx). This will evolve as I build more understanding.

## Item breakdown
[done] * README.md checkin
[done] * Basic ASP.NET web service with in-memory database integration.
[done] * Add DataSync support
       * Understand schema evolution (since this will be crucial as project evolves)
[done] * Add a Basic .NET MAUI Android App.
       * Dynamic input types (not just yes/no, but time targets, etc.)
[done] * Insights (Graphs for success rates)
       * Unit tests for datasync Service
       * Real database integration with service
       * Prevent over-posting
       * Add dynamic Activities for each new behavior we want to track. Mock implementations for data service that we need for this app.
       * Evolve schemas if necessary on DataSync.
       * Integrate with DataSync service.
       * Tests.
       * Authentication support for DataSync service
       * State of the art secrets management (remove from code and put into keyvault / etc.).
       * Publish app.
       * Understanding Alexa Skill integration.
       * Options for Google Home voice assistant integration.

## Project Tracking
In order to keep track of the progress of this project and not drop the ball like on so many other occasions I have done with other stuff, I'm using some ideas from https://peopleandprojectspodcast.com/index.php/en/podcast-episodes/633-ppp-362-surprising-lessons-from-the-science-of-motivation-2.html . I will update estimated percentage of work done in this project periodically.

## Estimated Completion Percentage
3% complete (based on above checklist)

## Learnings
Hope to learn about Azure App Services, Azure Web Apps, DataSync services, Alexa / Google Home integrations, Xamarin/.NET MAUI cross-platform development. 

## Resources referenced:
* App Development
1. Xamarin Hello world https://dotnet.microsoft.com/en-us/learn/xamarin/hello-world-tutorial/intro
2. Xamarin app development sample: https://docs.microsoft.com/en-us/azure/developer/mobile-apps/azure-mobile-apps/quickstarts/xamarin-android/?pivots=vs2022-windows
   This sample provides an ASP.NET backend service that connects to a database, and a Xamarin Android frontend (among others) that can interact with the service.
3. .NET MAUI - https://docs.microsoft.com/en-us/dotnet/maui/what-is-maui
4. Basic .NET MAUI App covering XAML / code-behind, navigation, views and models, etc. https://docs.microsoft.com/en-us/dotnet/maui/tutorials/notes-app/
5. .NET MAUI ListView does not update even with an ObservableCollection: https://stackoverflow.com/questions/72623945/net-maui-cannot-get-updated-fields-in-an-observable-collection-to-update-in-bou
6. Exploration on chart controls in .NET MAUI - syncfusion chart controls: exploring https://help.syncfusion.com/maui/cartesian-charts/line?cs-save-lang=1&cs-lang=xaml
   - Getting started with Cartesian chart - https://help.syncfusion.com/maui/cartesian-charts/getting-started

* Consuming DataSync Service
1. How to use the Azure Mobile Apps client library for .NET : Consume the data sync service
 https://docs.microsoft.com/en-us/azure/developer/mobile-apps/azure-mobile-apps/howto/client/dotnet

* DataSync Service (ASP.NET)
1. (Not relevant, refer step 3 with DataSync service) A simpler ASP.NET standalone app development sample: https://docs.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-dotnet-sqldatabase
   A complete ASP.NET standalone app that connects to a SQL Server backend.
2. Creating ASP.NET Core data sync server: https://docs.microsoft.com/en-us/azure/developer/mobile-apps/azure-mobile-apps/howto/server/dotnet-core. This references a more basic tutorial of creating an ASP.NET core service.
3. ASP.NET MVC: https://dotnet.microsoft.com/en-us/apps/aspnet/mvc
4. Unit test ASP.NET Web API 2: https://docs.microsoft.com/en-us/aspnet/web-api/overview/testing-and-debugging/unit-testing-with-aspnet-web-api#addtoexisting
Mocking Entity Framework when Unit Testing ASP.NET Web API 2
https://docs.microsoft.com/en-us/aspnet/web-api/overview/testing-and-debugging/mocking-entity-framework-when-unit-testing-aspnet-web-api-2
