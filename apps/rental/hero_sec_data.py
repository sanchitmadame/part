import random

data = [
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/c65c92bf-67e7-4c9d-a0b6-3847c41a67f3"
    },
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/c65c92bf-67e7-4c9d-a0b6-3847c41a67f3"
    },
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/ff19e931-2366-4d40-8719-d8d884aefe3c"
    },
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/ff19e931-2366-4d40-8719-d8d884aefe3c"
    },
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/619eaa70-570d-4aa9-83ad-4fc885a24b4f"
    },
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/619eaa70-570d-4aa9-83ad-4fc885a24b4f"
    },
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/a3026ec0-1a00-4561-9590-bed738a4e232"
    },
    {
        "state": "Cairo Governorate",
        "city": "New Cairo 1",
        "image": "https://orbirental-images.s3.amazonaws.com/359e9e1a-5b40-4719-8dc1-7e08c5ee5d00"
    },
    {
        "state": "AL",
        "city": "North coast",
        "image": "https://orbirental-images.s3.amazonaws.com/97e0bd14-4404-433d-9eec-caa8cd3c955b"
    },
    {
        "state": "AL",
        "city": "El Gouna",
        "image": "https://orbirental-images.s3.amazonaws.com/d6ab25ab-8bbd-4786-9ef2-facabcff6bc8"
    },
    {
        "state": "California",
        "city": "San Francisco",
        "image": "https://encrypted-tbn1.gstatic.com/images?q=tbn:ANd9GcRfTA6qg3wFq2p6hf8jI9a68AR_tmA1mEmAnL3xijG6742a3r1B"
    },
    {
        "state": "California",
        "city": "San Francisco",
        "image": "https://encrypted-tbn1.gstatic.com/images?q=tbn:ANd9GcRfTA6qg3wFq2p6hf8jI9a68AR_tmA1mEmAnL3xijG6742a3r1B"
    },
    {
        "state": "California",
        "city": "San Francisco",
        "image": "https://encrypted-tbn1.gstatic.com/images?q=tbn:ANd9GcRfTA6qg3wFq2p6hf8jI9a68AR_tmA1mEmAnL3xijG6742a3r1B"
    }
]


def get_random_data():
    global data
    try:
        index = random.randint(0, len(data)-1)
        return data[index]
    except Exception as e:
        return {'state': '', 'city': '', 'image': ''}
