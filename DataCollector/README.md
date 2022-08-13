# Behavior Data Collector

The vision of this project is to create an extensible database layer to capture behaviors and count of their correct or incorrect outcomes, followed by multiple user interface options to integrate with this layer, starting out with mobile apps followed by voice assistant integrations.

## Components
Components and their interactions are at [Components.docx](./Components.docx). This will evolve as I build more understanding.

## Item breakdown
* README.md checkin
* Basic ASP.NET web (DataSync) service with database integration.
* Understand schema evolution (since this will be crucial as project evolves)
* Add a Basic Xamarin Android App.
* Add dynamic Activities for each new behavior we want to track. Mock implementations for data service that we need for this app.
* Evolve schemas if necessary on DataSync.
* Integrate with DataSync service.
* Tests.
* State of the art secrets management (remove from code and put into keyvault / etc.).
* Publish app.
* Understanding Alexa Skill integration.
* Options for Google Home voice assistant integration.

## Project Tracking
In order to keep track of the progress of this project and not drop the ball like on so many other occasions I have done with other stuff, I'm using some ideas from [a link]https://peopleandprojectspodcast.com/index.php/en/podcast-episodes/633-ppp-362-surprising-lessons-from-the-science-of-motivation-2.html . I will update estimated percentage of work done in this project periodically.

1% complete (README.md checkin)

## Learnings
Hope to learn about Azure App Services, Azure Web Apps, DataSync services, Alexa / Google Home integrations, Xamarin cross-platform development. 

## Resources referenced:
1. Xamarin app development sample: https://docs.microsoft.com/en-us/azure/developer/mobile-apps/azure-mobile-apps/quickstarts/xamarin-android/?pivots=vs2022-windows
   This sample provides an ASP.NET backend service that connects to a database, and a Xamarin Android frontend (among others) that can interact with the service.
2. (Not relevant, refer step 3 with DataSync service) A simpler ASP.NET standalone app development sample: https://docs.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-dotnet-sqldatabase
   A complete ASP.NET standalone app that connects to a SQL Server backend.
3. Creating ASP.NET Core data sync server: https://docs.microsoft.com/en-us/azure/developer/mobile-apps/azure-mobile-apps/howto/server/dotnet-core. This references a more basic tutorial of creating an ASP.NET core service.
4. ASP.NET MVC: https://dotnet.microsoft.com/en-us/apps/aspnet/mvc
