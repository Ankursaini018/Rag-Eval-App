# Answers nobody flagged (skim these)

No retrieval miss, no refusal problem, and the judge said faithful. But faithful is not the same as correct. Compare each model answer with the reference answer and note any that are wrong.


## q001 (single_fact)
**Q:** What does FastAPI do with a BackgroundTasks object passed to a path operation function?

**Reference:** FastAPI creates the BackgroundTasks object and passes it to the declared parameter.

**Model:** FastAPI automatically creates a `BackgroundTasks` instance and injects it into the path‑operation function.  
When the function returns, FastAPI will execute all tasks that were added to that instance (via `.add_task()`) in the background, after the response has been sent to the client.  

[1] [2]


## q002 (single_fact)
**Q:** What file makes a directory a Python package in the FastAPI multiple-files example?

**Reference:** An __init__.py file makes the directory a Python package.

**Model:** The file that makes a directory a Python package in the FastAPI multiple‑files example is an empty `__init__.py` file. [1]


## q003 (single_fact)
**Q:** Where should Field be imported from when defining Pydantic model fields?

**Reference:** Field should be imported directly from pydantic, rather than from fastapi.

**Model:** Field should be imported directly from **pydantic** (not from fastapi). [1]


## q006 (single_fact)
**Q:** Which FastAPI parameter type must you use to declare a cookie parameter instead of a query parameter?

**Reference:** You must use Cookie to declare a cookie parameter; otherwise FastAPI interprets it as a query parameter.

**Model:** Use the `Cookie` parameter type to declare a cookie parameter instead of a query parameter. [1]


## q007 (single_fact)
**Q:** What three components make up an origin in CORS?

**Reference:** An origin is the combination of the protocol, domain, and port.

**Model:** An origin in CORS is made up of three components: the protocol (e.g., `http`, `https`), the domain (e.g., `myapp.com`, `localhost`), and the port (e.g., `80`, `443`, `8080`).【1】


## q008 (single_fact)
**Q:** What value does Python assign to __name__ when a module is run directly?

**Reference:** When the file is run directly, Python sets __name__ to the string __main__.

**Model:** When a module is executed directly (e.g., via `uv run python myapp.py`), Python sets the module’s `__name__` variable to the string `"__main__"`. [1]


## q009 (single_fact)
**Q:** What does jsonable_encoder return when given a Pydantic model?

**Reference:** It returns a JSON-compatible Python data structure, such as a dictionary, with values and nested values that can be encoded as JSON.

**Model:** `jsonable_encoder` returns a JSON‑compatible Python data structure – for a Pydantic model it produces a `dict` (with any non‑JSON types, such as `datetime`, converted to JSON‑friendly values like strings) [1].


## q010 (single_fact)
**Q:** How is datetime.timedelta represented in FastAPI requests and responses?

**Reference:** It is represented as a float containing the total number of seconds.

**Model:** `datetime.timedelta` is represented as a **float** of total seconds in both requests and responses. Pydantic also allows an ISO 8601 time‑difference encoding, but the default FastAPI representation is the float of seconds. [3]


## q011 (multi_chunk)
**Q:** When should you use FastAPI BackgroundTasks instead of a larger background-job system such as Celery?

**Reference:** Use BackgroundTasks for small background tasks or when the task needs to access variables and objects from the same FastAPI process. For heavy background computation that can run independently across multiple processes or servers, a larger system such as Celery is more appropriate.

**Model:** Use `BackgroundTasks` when the work is small, quick, and can run in the same process—such as sending an email notification or logging a request—so you don’t need a separate worker or message queue. If the task is heavy, long‑running, or you don’t need to share memory or objects with the FastAPI app, a larger system like Celery is preferable. [1]


## q013 (multi_chunk)
**Q:** How can nested Pydantic models be used for lists of objects, and what additional nesting can be defined inside those models?

**Reference:** Pydantic models can be used as the element type of lists or sets, allowing a field such as images to contain a list of image objects. Models can also be nested arbitrarily deeply; for example, an Offer can contain a list of Items, which can themselves contain an optional list of Images.

**Model:** Nested Pydantic models can be used for lists of objects by declaring a field whose type is a list (or set) of a sub‑model, e.g. `images: list[Image]`. This tells FastAPI to expect, convert, validate and document a JSON array of `Image` objects [1][5].  

Inside those sub‑models you can add further nested structures, such as additional lists or sets of other sub‑models, or even deeper nested models. For example, an `Item` model could contain an optional list of `Image` models, and an `Offer` model could contain a list of `Item` models, each of which may again contain lists of `Image` models [5].


## q015 (multi_chunk)
**Q:** How does FastAPI use response_model when the declared return type differs from the response model, and how can it prevent a password from appearing in the response?

**Reference:** If both a return type and response_model are declared, response_model takes priority for FastAPI's validation and documentation. By using an output model that does not contain the password as the response_model, FastAPI filters out the password even if the function returns the input model containing it.

**Model:** FastAPI gives the `response_model` priority over the function’s return‑type annotation.  
When the two differ, FastAPI still uses the declared `response_model` to validate, document, serialize and **filter** the data that is actually sent back to the client. The return‑type annotation is only used for editor and type‑checker support; it does not affect the output that the client receives [1][3].

To keep a password from appearing in the response, you can:

1. Define an input model that contains the plaintext password (e.g., `UserIn`).  
2. Define a separate output model that omits the password field (e.g., `UserOut`).  
3. Return the input model instance from the path‑operation function but set `response_model=UserOut` in the decorator.  
   FastAPI will then filter out the password field before serializing the response, so the client never receives it [1][3].

This approach lets you keep the full data in your application logic while ensuring that sensitive fields are excluded from the HTTP response.


## q021 (single_fact)
**Q:** What command should be used to run a FastAPI application in production?

**Reference:** The documentation recommends using `fastapi run` for production.

**Model:** Use the `fastapi run` command for production. [2]


## q022 (single_fact)
**Q:** How should you send an HTTP error response when using FastAPI's HTTPException?

**Reference:** You should raise the HTTPException rather than return it.

**Model:** To send an HTTP error response in FastAPI you raise an `HTTPException` from your code.  
When the exception is raised, FastAPI intercepts it and returns an HTTP response with the status code and detail you provided.  

```python
from fastapi import HTTPException

# Example: return a 404 error
raise HTTPException(status_code=404, detail="Item not found")
```

This will produce an HTTP response with status code 404 and a JSON body containing the `detail` message.  
[3]


## q023 (single_fact)
**Q:** Which decorator is used to create an HTTP middleware in FastAPI?

**Reference:** The `@app.middleware("http")` decorator is used to create an HTTP middleware.

**Model:** The decorator used to create an HTTP middleware in FastAPI is `@app.middleware("http")`【1】.


## q024 (single_fact)
**Q:** What Python type can you declare for a FastAPI path parameter to make it an integer?

**Reference:** You can declare the path parameter with the Python `int` type.

**Model:** You can declare the path parameter with the Python type `int` to make it an integer. [1]


## q025 (single_fact)
**Q:** What default value makes a FastAPI query parameter optional?

**Reference:** Setting the query parameter's default value to `None` makes it optional.

**Model:** A FastAPI query parameter is optional when its default value is set to `None`【2】【4】.


## q027 (paraphrase)
**Q:** If an API also serves a built frontend, which one takes precedence when a request matches both a normal API route and a frontend file?

**Reference:** The normal FastAPI path operation takes precedence over the frontend files.

**Model:** The normal FastAPI path operation takes precedence over the frontend file. If a request matches both a normal API route and a frontend file, the API route will be served first. [1]


## q028 (paraphrase)
**Q:** Which metadata field identifies the release number of your own API application rather than the OpenAPI specification itself?

**Reference:** The `version` field identifies the version of your own application, not the version of OpenAPI.

**Model:** The metadata field that identifies the release number of your own API application is `version`【1】.


## q029 (paraphrase)
**Q:** Where should an HTTP response code be configured when defining a FastAPI endpoint?

**Reference:** The response status code is configured on the path operation decorator, such as `@app.get()` or `@app.post()`.

**Model:** The HTTP status code is set on the **path‑operation decorator** itself, using the `status_code` parameter (or a constant from `fastapi.status`). It is not passed to the path‑operation function. [1][2]


## q031 (paraphrase)
**Q:** What must be installed before an API can accept files uploaded by clients?

**Reference:** The `python-multipart` package must be installed because uploaded files are sent as form data.

**Model:** You must install the `python-multipart` package before an API can accept files uploaded by clients. [1]


## q032 (paraphrase)
**Q:** Which HTTP number normally indicates that a new database record was successfully created?

**Reference:** HTTP status code `201` (Created) is commonly used after creating a new database record.

**Model:** The HTTP status code that normally indicates a new database record was successfully created is **201**. [1]


## q033 (paraphrase)
**Q:** What mechanism lets a browser receive incremental updates pushed from a FastAPI server over HTTP?

**Reference:** Server-Sent Events (SSE) provide a standard way to stream data from the server to the client over HTTP.

**Model:** The mechanism is **Server‑Sent Events (SSE)**, which streams incremental updates from the FastAPI server to the browser using the `EventSourceResponse` class.


## q034 (paraphrase)
**Q:** What does mounting a static-file application under a URL prefix allow that application to handle?

**Reference:** It allows the independent application to handle that path and all of its sub-paths.

**Model:** Mounting a static‑file application under a URL prefix lets it take over handling **all sub‑paths that start with that prefix**. In other words, any request whose path begins with the mount point (e.g., `"/static"`) will be routed to the mounted `StaticFiles` application, which then serves the corresponding file from the specified directory. [1]


## q035 (paraphrase)
**Q:** How can an endpoint begin delivering a sequence of JSON objects before the complete sequence has been produced?

**Reference:** It can use `yield` in the path operation function to produce each JSON Lines item one at a time.

**Model:** An endpoint can start sending items as soon as they are produced by using a generator (or async generator) in the path‑operation function.  
Instead of returning a full collection, the function `yield`s each `Item` (or any JSON‑serialisable object) as it becomes available. FastAPI will stream those yielded objects to the client as JSON Lines, allowing the client to consume earlier items while the rest are still being generated. [1]


## q036 (tricky)
**Q:** If a FastAPI background task is supposed to notify a client, at what point relative to the HTTP response does the task actually run?

**Reference:** The background task runs after the response has been sent, so the client does not have to wait for the task to finish.

**Model:** The background task is executed **after** the HTTP response has been sent to the client.  
FastAPI creates the `BackgroundTasks` object, you add tasks to it, and FastAPI runs those tasks once the response is returned to the client.  

[2] and [1]


## q037 (tricky)
**Q:** In a multi-file FastAPI project, what specifically makes a directory a Python package rather than merely a directory containing modules?

**Reference:** The presence of an `__init__.py` file makes the directory a Python package and allows code to be imported between files.

**Model:** A directory becomes a Python package when it contains an `__init__.py` file (even if empty). That file signals to Python that the directory should be treated as a package, allowing its modules to be imported from other files. [1]


## q038 (tricky)
**Q:** Suppose an existing item has a stored `tax` value of 20.2, but a PUT request omits `tax`. Does PUT preserve 20.2 automatically?

**Reference:** No. PUT replaces the existing data, so the input model's default value for `tax` can replace the previously stored value.

**Model:** No. A `PUT` request replaces the entire item, so if the body does not include the `tax` field it will be set to its default value (`10.5`) rather than preserving the existing `20.2` value【1】.


## q039 (tricky)
**Q:** A frontend and backend both use `localhost`, but one runs on port 8080 and the other on port 80. Does CORS consider them the same origin merely because the hostname matches?

**Reference:** No. Different ports make them different origins, even when both use `localhost`.

**Model:** No. CORS treats them as different origins because the port is part of the origin. The origin is the combination of protocol, domain, and port, so `http://localhost:8080` and `http://localhost:80` (or `http://localhost`) are distinct origins. [1]


## q041 (tricky)
**Q:** If a FastAPI field uses `datetime.timedelta`, is that value represented as an ISO 8601 string in requests and responses in the same way as `datetime.datetime`?

**Reference:** No. `datetime.timedelta` is represented as a float containing the total number of seconds, while `datetime.datetime` is represented as an ISO 8601 string.

**Model:** No. A `datetime.timedelta` field is represented as a float of total seconds (or optionally an ISO 8601 time‑difference string, but not by default) in requests and responses, unlike `datetime.datetime` which is always an ISO 8601 string【1】.


## q042 (tricky)
**Q:** If a parameter is intended to come from an HTTP header but is declared without `Header`, will FastAPI automatically recognize it as a header because of its name?

**Reference:** No. You need to use `Header`; otherwise FastAPI interprets the parameter as a query parameter.

**Model:** No. FastAPI only treats a parameter as a header when it is explicitly declared with `Header`. If you omit `Header`, the parameter will be interpreted as a query parameter (or another type based on its declaration) regardless of its name. [2]


## q043 (tricky)
**Q:** Does FastAPI middleware execute only before a path operation, or can it also modify a response after that path operation has generated it?

**Reference:** It can do both: middleware processes the request before the path operation and can modify the generated response before returning it.

**Model:** FastAPI middleware runs **both** before a path operation and after the path operation has produced a response.  
It can inspect or change the request before it reaches the route, and it can also inspect or modify the response before it is sent back to the client.  

- The middleware function receives the request, calls `call_next(request)` to get the response, and then can alter that response before returning it.  
- On the response path, the outermost middleware runs last, allowing it to modify the final response.  

[1]  
[4]


## q044 (tricky)
**Q:** When reading an `UploadFile` inside an `async def` path operation, can you call `myfile.read()` without `await` and still use the asynchronous file method correctly?

**Reference:** No. The `UploadFile` methods are asynchronous, so inside an `async def` path operation they need to be awaited, such as `await myfile.read()`.

**Model:** No. The `read()` method on an `UploadFile` is an `async` method, so you must `await` it to execute correctly. Calling it without `await` will return a coroutine object instead of the file contents. [1]


## q045 (tricky)
**Q:** If the value returned by a FastAPI endpoint is a dictionary but you want FastAPI to validate and document it as a Pydantic model, should `response_model` be placed on the path operation function's parameter list?

**Reference:** No. `response_model` is a parameter of the path operation decorator, such as `@app.get()` or `@app.post()`, not of the path operation function itself.

**Model:** No. `response_model` is a parameter of the path‑operation decorator (`@app.get()`, `@app.post()`, …), not a parameter in the function’s signature. It should be passed to the decorator, not to the function itself. [1]


## q049 (single_fact)
**Q:** From which package should `Field` be imported when adding validation and metadata to Pydantic model attributes?

**Reference:** `Field` should be imported directly from `pydantic`.

**Model:** `Field` should be imported directly from the **pydantic** package, not from fastapi. [1]


## q050 (single_fact)
**Q:** What is the purpose of the `__name__ == "__main__"` check in a FastAPI application's Python file?

**Reference:** It allows code to run when the file is executed directly, while preventing that code from running when the module is imported by another file.

**Model:** The `__name__ == "__main__"` check ensures that the code inside it (e.g., `uvicorn.run(app, …)`) is executed only when the file is run directly (e.g., `uv run python myapp.py`). It prevents that code from running when the module is imported elsewhere, such as `from myapp import app`. [1]
