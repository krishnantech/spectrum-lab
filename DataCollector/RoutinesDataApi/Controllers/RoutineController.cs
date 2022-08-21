using Microsoft.AspNetCore.Datasync;
using Microsoft.AspNetCore.Datasync.EFCore;
using Microsoft.AspNetCore.Mvc;
using RoutinesDataApi.Models;

[Route("tables/[controller]")]
public class RoutineController : TableController<Routine>
{
    public RoutineController(RoutinesDbContext context) : base()
    {
        Repository = new EntityTableRepository<Routine>(context);
    }
}