using Microsoft.AspNetCore.Datasync;
using Microsoft.AspNetCore.Datasync.EFCore;
using Microsoft.AspNetCore.Mvc;
using RoutinesDataApi.Models;

[Route("tables/[controller]")]
public class RoutineTaskController : TableController<RoutineTask>
{
    public RoutineTaskController(RoutinesDbContext context) : base()
    {
        Repository = new EntityTableRepository<RoutineTask>(context);
    }
}