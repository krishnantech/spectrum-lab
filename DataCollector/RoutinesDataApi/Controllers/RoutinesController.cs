using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using RoutinesDataApi.Models;

namespace RoutinesDataApi.Controllers
{
    [Route("api/[controller]")]
    [ApiController]
    public class RoutinesController : ControllerBase
    {
        private readonly RoutinesDbContext _context;

        public RoutinesController(RoutinesDbContext context)
        {
            _context = context;
        }

        // GET: api/Routines
        [HttpGet]
        public async Task<ActionResult<IEnumerable<Routine>>> GetRoutines()
        {
          if (_context.Routines == null)
          {
              return NotFound();
          }
            return await _context.Routines.ToListAsync();
        }

        // GET: api/Routines/5/Tasks
        [HttpGet("{routineId}/Tasks")]
        public async Task<ActionResult<IEnumerable<RoutineTask>>> GetRoutineTasks(string routineId)
        {
            var routine = await GetRoutine(routineId);
            if (routine == null)
            {
                return NotFound();
            }

            return await _context.RoutineTasks.Where(routineTask => (routineTask.RoutineId == routineId)).ToListAsync();
        }

        // GET: api/Routines/5
        [HttpGet("{id}")]
        public async Task<ActionResult<Routine>> GetRoutine(string id)
        {
            if (_context.Routines == null)
            {
                return NotFound();
            }
            var routine = await _context.Routines.FindAsync(id);

            if (routine == null)
            {
                return NotFound();
            }

            return routine;
        }

        // GET: api/Routines/5/Tasks/1
        [HttpGet("{routineId}/Tasks/{id}")]
        public async Task<ActionResult<RoutineTask>> GetRoutineTask(string routineId, string id)
        {
            var routine = await GetRoutine(routineId);
            if (routine == null)
            {
                return NotFound();
            }

            var routineTask = await _context.RoutineTasks.FindAsync(id);
            if(routineTask == null
                || routineTask.RoutineId != routineId)
            {
                return NotFound();
            }

            return routineTask;
        }

        // PUT: api/Routines/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutRoutine(string id, Routine routine)
        {
            if (id != routine.Id)
            {
                return BadRequest();
            }

            _context.Entry(routine).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!RoutineExists(id))
                {
                    return NotFound();
                }
                else
                {
                    throw;
                }
            }

            return NoContent();
        }

        // POST: api/Routines
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<Routine>> PostRoutine(Routine routine)
        {
          if (_context.Routines == null)
          {
              return Problem("Entity set 'RoutinesDbContext.Routines'  is null.");
          }
            _context.Routines.Add(routine);
            await _context.SaveChangesAsync();

            return CreatedAtAction(nameof(GetRoutine), new { id = routine.Id }, routine);
        }

        // POST: api/Routines/{routineId}/Tasks
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost("{routineId}/Tasks")]
        public async Task<ActionResult<RoutineTask>> PostRoutineTask(string routineId, RoutineTask routineTask)
        {
            if (_context.RoutineTasks == null)
            {
                return Problem("Entity set 'RoutinesDbContext.RoutineTasks'  is null.");
            }

            var routine = await GetRoutine(routineId);
            if (routine == null)
            {
                return NotFound(routine);
            }

            // If the task belongs to some other routine, reject it.
            if(routineTask.RoutineId != routineId)
            {
                return BadRequest(string.Format("RoutineTask belongs to a different routine (with id {0}) than expected routine (id {1})", routineTask.RoutineId, routineId));
            }

            _context.RoutineTasks.Add(routineTask);
            await _context.SaveChangesAsync();

            return CreatedAtAction(nameof(GetRoutineTask), new { routineId = routineId, id = routineTask.Id }, routineTask);
        }

        // DELETE: api/Routines/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteRoutine(string id)
        {
            if (_context.Routines == null)
            {
                return NotFound();
            }
            var routine = await _context.Routines.FindAsync(id);
            if (routine == null)
            {
                return NotFound();
            }

            _context.Routines.Remove(routine);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool RoutineExists(string id)
        {
            return (_context.Routines?.Any(e => e.Id == id)).GetValueOrDefault();
        }
    }
}
